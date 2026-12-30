from fastapi import APIRouter, Depends, HTTPException, Header, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from ..database import get_db
from ..auth import verify_supabase_token
from ..models_nursepass import (
    NursePassUserProfile,
    NursePassSubscription,
    NursePassPaymentHistory,
    NursePassNotificationPref,
    NursePassUserActivity,
    NursePassExamPref,
)

router = APIRouter(prefix="/api/v1/auth", tags=["NursePass Auth & Profile Management"])


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    mobile: Optional[str] = None
    country: Optional[str] = None
    qualification: Optional[str] = None
    experience: Optional[str] = None
    employer: Optional[str] = None
    target_exam: Optional[str] = None
    target_exam_date: Optional[str] = None
    daily_study_goal_mins: Optional[int] = None
    avatar_url: Optional[str] = None


class OnboardingRequest(BaseModel):
    target_exam: str
    target_exam_date: Optional[str] = None
    qualification: Optional[str] = None
    experience: Optional[str] = None
    employer: Optional[str] = None
    daily_study_goal_mins: Optional[int] = 60
    weak_topics: Optional[List[str]] = []


class NotificationPrefRequest(BaseModel):
    email_updates: bool = True
    sms_updates: bool = False
    exam_reminders: bool = True
    promotional_emails: bool = True


def get_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db),
) -> NursePassUserProfile:
    """Validates Supabase JWT token and resolves the NursePass user profile."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Bearer authentication token.",
        )

    token = authorization.split(" ", 1)[1].strip()
    if not token or token in ("mock-dev-token", "fmge-dev-token"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Valid Supabase session token required.",
        )

    payload = verify_supabase_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated token does not include a user subject.",
        )

    email = payload.get("email") or ""
    user_meta = payload.get("user_metadata") or {}
    full_name = user_meta.get("full_name") or user_meta.get("name") or (email.split("@")[0] if email else "Nurse User")
    app_meta = payload.get("app_metadata") or {}
    jwt_role = app_meta.get("role") or payload.get("role")

    profile = db.query(NursePassUserProfile).filter(NursePassUserProfile.id == user_id).first()
    if not profile:
        initial_role = "platform_admin" if jwt_role in ("super_admin", "platform_admin", "nursepass_admin") else "student"
        profile = NursePassUserProfile(
            id=user_id,
            email=email or f"{user_id}@verified.local",
            full_name=full_name,
            role=initial_role,
            target_exam="NCLEX-RN",
            onboarding_completed=False,
            is_suspended=False,
        )
        db.add(profile)
        db.add(NursePassSubscription(user_id=user_id, plan_id="free", status="active"))
        db.add(NursePassNotificationPref(user_id=user_id))
        db.commit()
        db.refresh(profile)

    if getattr(profile, "is_suspended", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is suspended. Contact platform support.",
        )

    return profile


def require_role(allowed_roles: List[str]):
    """RBAC guard dependency allowing privileged admins alongside specific roles."""
    normalized_allowed = set(allowed_roles)
    if "platform_admin" in normalized_allowed or "super_admin" in normalized_allowed:
        normalized_allowed.update({"platform_admin", "super_admin", "nursepass_admin", "admin"})

    def role_checker(current_user: NursePassUserProfile = Depends(get_current_user)):
        if current_user.role not in normalized_allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Requires one of roles: {sorted(normalized_allowed)}",
            )
        return current_user

    return role_checker


def require_subscription(allowed_plans: List[str]):
    """Subscription access control guard dependency."""
    def subscription_checker(
        current_user: NursePassUserProfile = Depends(get_current_user),
        db: Session = Depends(get_db),
    ):
        sub = db.query(NursePassSubscription).filter(NursePassSubscription.user_id == current_user.id).first()
        plan_id = sub.plan_id if sub else "free"
        if plan_id not in allowed_plans:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail=f"Upgrade required. Feature accessible on plans: {allowed_plans}",
            )
        return current_user

    return subscription_checker


@router.get("/me")
def get_user_me(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sub = db.query(NursePassSubscription).filter(NursePassSubscription.user_id == current_user.id).first()
    notif = db.query(NursePassNotificationPref).filter(NursePassNotificationPref.user_id == current_user.id).first()

    return {
        "status": "success",
        "profile": current_user,
        "subscription": {
            "plan_id": sub.plan_id if sub else "free",
            "status": sub.status if sub else "active",
            "current_period_end": sub.expiry_date if sub else None,
        },
        "notification_preferences": notif,
    }


@router.post("/profile")
def update_user_profile(
    req: ProfileUpdateRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if req.full_name is not None:
        current_user.full_name = req.full_name
    if req.mobile is not None:
        current_user.mobile = req.mobile
    if req.country is not None:
        current_user.country = req.country
    if req.qualification is not None:
        current_user.qualification = req.qualification
    if req.experience is not None:
        current_user.experience = req.experience
    if req.employer is not None:
        current_user.employer = req.employer
    if req.target_exam is not None:
        current_user.target_exam = req.target_exam
    if req.target_exam_date is not None:
        current_user.target_exam_date = req.target_exam_date
    if req.daily_study_goal_mins is not None:
        current_user.daily_study_goal_mins = req.daily_study_goal_mins
    if req.avatar_url is not None:
        current_user.avatar_url = req.avatar_url

    db.add(
        NursePassUserActivity(
            user_id=current_user.id,
            activity_type="profile_update",
            description="Updated personal and professional profile information",
        )
    )
    db.commit()
    db.refresh(current_user)

    return {"status": "success", "message": "Profile updated successfully", "profile": current_user}


@router.post("/onboarding")
def complete_onboarding_wizard(
    req: OnboardingRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.target_exam = req.target_exam
    if req.target_exam_date:
        current_user.target_exam_date = req.target_exam_date
    if req.qualification:
        current_user.qualification = req.qualification
    if req.experience:
        current_user.experience = req.experience
    if req.employer:
        current_user.employer = req.employer
    if req.daily_study_goal_mins:
        current_user.daily_study_goal_mins = req.daily_study_goal_mins
    current_user.onboarding_completed = True

    exam_pref = db.query(NursePassExamPref).filter(NursePassExamPref.user_id == current_user.id).first()
    if not exam_pref:
        exam_pref = NursePassExamPref(user_id=current_user.id)
        db.add(exam_pref)

    exam_pref.target_exam = req.target_exam
    exam_pref.target_date = req.target_exam_date
    if req.daily_study_goal_mins:
        exam_pref.study_hours_per_day = max(1, req.daily_study_goal_mins // 60)
    exam_pref.weak_topics = req.weak_topics or []

    db.add(
        NursePassUserActivity(
            user_id=current_user.id,
            activity_type="onboarding_completed",
            description=f"Completed onboarding wizard for exam: {req.target_exam}",
        )
    )
    db.commit()
    db.refresh(current_user)

    return {"status": "success", "message": "Onboarding completed successfully", "profile": current_user}


@router.post("/notifications")
def update_notification_preferences(
    req: NotificationPrefRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = db.query(NursePassNotificationPref).filter(NursePassNotificationPref.user_id == current_user.id).first()
    if not notif:
        notif = NursePassNotificationPref(user_id=current_user.id)
        db.add(notif)

    notif.email_updates = req.email_updates
    notif.sms_updates = req.sms_updates
    notif.exam_reminders = req.exam_reminders
    notif.promotional_emails = req.promotional_emails

    db.commit()
    return {"status": "success", "message": "Notification preferences updated", "notification_preferences": notif}


@router.get("/activity")
def get_user_activity_logs(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logs = (
        db.query(NursePassUserActivity)
        .filter(NursePassUserActivity.user_id == current_user.id)
        .order_by(NursePassUserActivity.created_at.desc())
        .limit(20)
        .all()
    )
    return {"status": "success", "activity_logs": logs}


@router.get("/subscriptions")
def get_user_subscriptions(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sub = db.query(NursePassSubscription).filter(NursePassSubscription.user_id == current_user.id).first()
    payments = (
        db.query(NursePassPaymentHistory)
        .filter(NursePassPaymentHistory.user_id == current_user.id)
        .order_by(NursePassPaymentHistory.created_at.desc())
        .all()
    )
    return {
        "status": "success",
        "subscription": sub,
        "payment_history": payments,
    }
