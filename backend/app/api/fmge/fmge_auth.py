from datetime import datetime
import hashlib
import os
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...auth import verify_supabase_token
from ...database import get_db
from ...models import Order as AuraOrder, Profile as AuraProfile
from ...models_fmge import (
    FMGEDeviceSession,
    FMGEMockSession,
    FMGEQuestion,
    FMGEQuestionAttempt,
    FMGESubject,
    FMGESubscription,
    FMGEUserProfile,
)
from ...models_nursepass import NursePassSubscription

fmge_auth_router = APIRouter(prefix="/auth", tags=["FMGE AI Auth & Profile"])

FORBIDDEN_TOKENS = {"", "fmge-dev-token", "mock-dev-token", "dev-token", "demo-token", "null", "undefined"}
ROLE_ALIASES = {
    "admin": "platform_admin",
    "super_admin": "platform_admin",
    "fmge_admin": "platform_admin",
}


def _extract_bearer_token(request: Request) -> str:
    auth_header = request.headers.get("Authorization", "").strip()
    if not auth_header.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Authentication required. Missing Bearer token.")
    token = auth_header[7:].strip()
    if token in FORBIDDEN_TOKENS:
        raise HTTPException(status_code=401, detail="Invalid or placeholder token rejected. Please sign in.")
    return token


def _normalize_role(raw_role: Optional[str]) -> str:
    role = (raw_role or "student").strip().lower()
    if role in {"authenticated", "anon", ""}:
        return "student"
    return ROLE_ALIASES.get(role, role)


def get_fmge_current_user(request: Request, db: Session = Depends(get_db)) -> FMGEUserProfile:
    """Validate Supabase JWT strictly and return/provision the matching FMGEUserProfile."""
    token = _extract_bearer_token(request)
    claims = verify_supabase_token(token)
    user_id = claims.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Token subject (sub) missing.")

    email = claims.get("email") or ""
    user_meta = claims.get("user_metadata") or {}
    app_meta = claims.get("app_metadata") or {}
    resolved_role = _normalize_role(
        app_meta.get("role") or user_meta.get("role") or claims.get("role")
    )

    profile = db.query(FMGEUserProfile).filter(FMGEUserProfile.id == user_id).first()
    if not profile:
        default_name = (
            user_meta.get("full_name")
            or user_meta.get("name")
            or (email.split("@")[0] if email else "Medical Student")
        )
        profile = FMGEUserProfile(
            id=user_id,
            email=email or f"{user_id}@fmge.local",
            full_name=default_name,
            phone=user_meta.get("phone"),
            role=resolved_role,
            medical_college=user_meta.get("medical_college"),
            country_of_study=user_meta.get("country_of_study") or user_meta.get("country"),
            graduation_year=str(user_meta.get("graduation_year") or "") or None,
            target_exam=user_meta.get("target_exam") or "FMGE Dec 2026",
            study_status=user_meta.get("study_status") or "Intermediate",
            target_attempt=user_meta.get("target_attempt") or "Upcoming Exam",
            daily_study_hours=user_meta.get("daily_study_hours") or "2-4 Hours",
            weak_subjects=user_meta.get("weak_subjects") or [],
            strong_subjects=user_meta.get("strong_subjects") or [],
            preferred_study_mode=user_meta.get("preferred_study_mode") or "AI Tutor & QBank",
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    elif profile.is_suspended:
        raise HTTPException(
            status_code=403,
            detail="Your FMGE AI account has been suspended. Please contact support.",
        )

    # Track real active device session for security audit
    try:
        ua = (request.headers.get("user-agent") or "Web Client")[:140]
        ip = request.client.host if request.client else "unknown"
        sess_hash = hashlib.sha256(f"{user_id}:{ua}:{ip}".encode("utf-8")).hexdigest()[:24]
        sess_id = f"sess-{sess_hash}"
        existing_sess = db.query(FMGEDeviceSession).filter(FMGEDeviceSession.id == sess_id).first()
        if not existing_sess:
            db.add(
                FMGEDeviceSession(
                    id=sess_id,
                    user_id=user_id,
                    device=ua,
                    ip_address=ip,
                    location="Verified Web Session",
                    is_active=True,
                )
            )
            db.commit()
        elif existing_sess.is_active:
            existing_sess.last_active = datetime.utcnow()
            db.commit()
    except Exception:
        db.rollback()

    return profile


def require_fmge_role(allowed_roles: List[str]):
    """Enforce RBAC against persisted FMGEUserProfile.role."""
    normalized_allowed = {_normalize_role(r) for r in allowed_roles}

    def _checker(current_user: FMGEUserProfile = Depends(get_fmge_current_user)) -> FMGEUserProfile:
        user_role = _normalize_role(current_user.role)
        if user_role == "platform_admin":
            return current_user
        if user_role not in normalized_allowed:
            raise HTTPException(
                status_code=403,
                detail=f"Role '{user_role}' does not have permission to access this resource.",
            )
        return current_user

    return _checker


def _serialize_profile(profile: FMGEUserProfile) -> Dict[str, Any]:
    return {
        "id": profile.id,
        "email": profile.email,
        "full_name": profile.full_name,
        "phone": profile.phone,
        "role": profile.role,
        "medical_college": profile.medical_college,
        "country_of_study": profile.country_of_study,
        "country": profile.country_of_study,
        "graduation_year": profile.graduation_year,
        "target_exam": profile.target_exam,
        "study_status": profile.study_status,
        "target_attempt": profile.target_attempt,
        "daily_study_hours": profile.daily_study_hours,
        "weak_subjects": profile.weak_subjects or [],
        "strong_subjects": profile.strong_subjects or [],
        "preferred_study_mode": profile.preferred_study_mode,
        "onboarding_completed": bool(profile.onboarding_completed),
        "is_suspended": bool(profile.is_suspended),
        "email_notifications": bool(profile.email_notifications),
        "whatsapp_notifications": bool(profile.whatsapp_notifications),
        "study_reminders": bool(profile.study_reminders),
        "ai_notifications": bool(profile.ai_notifications),
        "quiet_hours_start": profile.quiet_hours_start,
        "quiet_hours_end": profile.quiet_hours_end,
        "created_at": profile.created_at.isoformat() if profile.created_at else None,
    }


class OnboardingPayload(BaseModel):
    full_name: Optional[str] = None
    medical_college: Optional[str] = None
    country_of_study: Optional[str] = None
    country: Optional[str] = None
    graduation_year: Optional[str] = None
    target_exam: Optional[str] = None
    exam_target: Optional[str] = None
    study_status: Optional[str] = None
    target_attempt: Optional[str] = None
    daily_study_hours: Optional[str] = None
    hours_per_day: Optional[str] = None
    weak_subjects: Optional[List[str]] = None
    strong_subjects: Optional[List[str]] = None
    preferred_study_mode: Optional[str] = None


class DiagnosticSubmission(BaseModel):
    answers: Any


class ProfileUpdatePayload(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    medical_college: Optional[str] = None
    country_of_study: Optional[str] = None
    country: Optional[str] = None
    graduation_year: Optional[str] = None
    target_exam: Optional[str] = None
    study_status: Optional[str] = None
    target_attempt: Optional[str] = None
    daily_study_hours: Optional[str] = None
    weak_subjects: Optional[List[str]] = None
    strong_subjects: Optional[List[str]] = None
    preferred_study_mode: Optional[str] = None


class RevokeSessionPayload(BaseModel):
    session_id: str


@fmge_auth_router.post("/onboarding")
def save_onboarding(
    payload: OnboardingPayload,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name:
        current_user.full_name = payload.full_name.strip()
    if payload.medical_college is not None:
        current_user.medical_college = payload.medical_college.strip() or None
    country = payload.country_of_study or payload.country
    if country is not None:
        current_user.country_of_study = country.strip() or None
    if payload.graduation_year is not None:
        current_user.graduation_year = str(payload.graduation_year).strip() or None
    target_exam = payload.target_exam or payload.exam_target
    if target_exam:
        current_user.target_exam = target_exam.strip()
    if payload.study_status:
        current_user.study_status = payload.study_status
    if payload.target_attempt:
        current_user.target_attempt = payload.target_attempt
    hours = payload.daily_study_hours or payload.hours_per_day
    if hours:
        current_user.daily_study_hours = str(hours)
    if payload.weak_subjects is not None:
        current_user.weak_subjects = payload.weak_subjects
    if payload.strong_subjects is not None:
        current_user.strong_subjects = payload.strong_subjects
    if payload.preferred_study_mode:
        current_user.preferred_study_mode = payload.preferred_study_mode

    current_user.onboarding_completed = True
    current_user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(current_user)
    return {
        "success": True,
        "message": "Onboarding saved to database.",
        "profile": _serialize_profile(current_user),
    }


@fmge_auth_router.get("/diagnostic-questions")
def get_diagnostic_questions(
    limit: int = 10,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    questions = (
        db.query(FMGEQuestion)
        .order_by(FMGEQuestion.id.asc())
        .limit(max(1, min(limit, 30)))
        .all()
    )
    return {
        "success": True,
        "questions": [
            {
                "id": q.id,
                "subject": q.subject,
                "subject_slug": q.subject_slug,
                "topic": q.topic,
                "difficulty": q.difficulty,
                "marks": q.marks,
                "is_ibq": bool(q.is_ibq),
                "image_url": q.image_url,
                "question_stem": q.question_stem,
                "options": q.options,
            }
            for q in questions
        ],
        "total": len(questions),
    }


@fmge_auth_router.post("/submit-diagnostic")
def submit_diagnostic_assessment(
    payload: DiagnosticSubmission,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    raw_answers = payload.answers
    parsed: Dict[int, int] = {}

    if isinstance(raw_answers, dict):
        for k, v in raw_answers.items():
            try:
                parsed[int(k)] = int(v)
            except (TypeError, ValueError):
                continue
    elif isinstance(raw_answers, list):
        for item in raw_answers:
            if isinstance(item, dict) and "question_id" in item and "selected_option" in item:
                try:
                    parsed[int(item["question_id"])] = int(item["selected_option"])
                except (TypeError, ValueError):
                    continue

    if not parsed:
        raise HTTPException(status_code=400, detail="No valid diagnostic answers submitted.")

    questions = db.query(FMGEQuestion).filter(FMGEQuestion.id.in_(list(parsed.keys()))).all()
    q_map = {q.id: q for q in questions}
    if not q_map:
        raise HTTPException(status_code=404, detail="Submitted question IDs were not found.")

    correct_count = 0
    subject_totals: Dict[str, Dict[str, int]] = {}
    results = []

    for q_id, selected in parsed.items():
        q = q_map.get(q_id)
        if not q:
            continue
        is_correct = selected == q.correct_option
        if is_correct:
            correct_count += 1

        bucket = subject_totals.setdefault(q.subject, {"correct": 0, "total": 0})
        bucket["total"] += 1
        if is_correct:
            bucket["correct"] += 1

        db.add(
            FMGEQuestionAttempt(
                user_id=current_user.id,
                question_id=q.id,
                subject=q.subject,
                topic=q.topic,
                selected_option=selected,
                correct_option=q.correct_option,
                is_correct=is_correct,
                time_taken_seconds=45,
                confidence_level="Medium",
            )
        )
        results.append(
            {
                "question_id": q.id,
                "subject": q.subject,
                "selected_option": selected,
                "correct_option": q.correct_option,
                "is_correct": is_correct,
                "explanation": q.explanation,
            }
        )

    total_answered = len(results)
    accuracy_pct = round((correct_count / total_answered) * 100.0, 1) if total_answered else 0.0

    weak_subjects = [
        subj for subj, counts in subject_totals.items()
        if counts["total"] > 0 and (counts["correct"] / counts["total"]) < 0.6
    ]
    strong_subjects = [
        subj for subj, counts in subject_totals.items()
        if counts["total"] > 0 and (counts["correct"] / counts["total"]) >= 0.7
    ]

    if weak_subjects:
        current_user.weak_subjects = weak_subjects
    if strong_subjects:
        current_user.strong_subjects = strong_subjects
    current_user.onboarding_completed = True
    current_user.updated_at = datetime.utcnow()
    db.commit()

    return {
        "success": True,
        "score": correct_count,
        "total": total_answered,
        "accuracy_pct": accuracy_pct,
        "weak_subjects": weak_subjects,
        "strong_subjects": strong_subjects,
        "recommended_plan": (
            "Rapid 45-Day Foundation & Weak Subject Boost"
            if accuracy_pct < 55
            else "120-Day Balanced High-Yield NBE Accelerator"
        ),
        "results": results,
    }


@fmge_auth_router.get("/profile")
def get_profile(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    sub = db.query(FMGESubscription).filter(FMGESubscription.user_id == current_user.id).first()
    attempts = db.query(FMGEQuestionAttempt).filter(FMGEQuestionAttempt.user_id == current_user.id).all()
    correct_attempts = sum(1 for a in attempts if a.is_correct)
    mocks_completed = (
        db.query(FMGEMockSession)
        .filter(FMGEMockSession.user_id == current_user.id, FMGEMockSession.status == "completed")
        .count()
    )

    return {
        "success": True,
        "profile": _serialize_profile(current_user),
        "subscription": {
            "plan_id": sub.plan_id if sub else "free",
            "status": sub.status if sub else "ACTIVE",
            "billing_cycle": sub.billing_cycle if sub else "monthly",
            "wallet_credits_inr": sub.wallet_credits_inr if sub else 0.0,
            "expires_at": sub.expires_at.isoformat() if sub and sub.expires_at else None,
        },
        "stats": {
            "questions_attempted": len(attempts),
            "accuracy_pct": round((correct_attempts / len(attempts)) * 100.0, 1) if attempts else 0.0,
            "mocks_completed": mocks_completed,
            "subjects_total": db.query(FMGESubject).count(),
        },
    }


@fmge_auth_router.put("/profile")
def update_profile(
    payload: ProfileUpdatePayload,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None and payload.full_name.strip():
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone.strip() or None
    if payload.medical_college is not None:
        current_user.medical_college = payload.medical_college.strip() or None
    country = payload.country_of_study or payload.country
    if country is not None:
        current_user.country_of_study = country.strip() or None
    if payload.graduation_year is not None:
        current_user.graduation_year = str(payload.graduation_year).strip() or None
    if payload.target_exam is not None:
        current_user.target_exam = payload.target_exam
    if payload.study_status is not None:
        current_user.study_status = payload.study_status
    if payload.target_attempt is not None:
        current_user.target_attempt = payload.target_attempt
    if payload.daily_study_hours is not None:
        current_user.daily_study_hours = payload.daily_study_hours
    if payload.weak_subjects is not None:
        current_user.weak_subjects = payload.weak_subjects
    if payload.strong_subjects is not None:
        current_user.strong_subjects = payload.strong_subjects
    if payload.preferred_study_mode is not None:
        current_user.preferred_study_mode = payload.preferred_study_mode

    current_user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(current_user)
    return {
        "success": True,
        "message": "Profile updated successfully.",
        "profile": _serialize_profile(current_user),
    }


@fmge_auth_router.get("/sso-products")
def get_sso_products(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    """Inspect real subscriptions across FMGE AI, NursePass, and Aura Routes for SSO switching."""
    aura_url = os.getenv("AURA_APP_URL", "https://auraroutes.com").rstrip("/")
    nursepass_url = os.getenv("NURSEPASS_APP_URL", "https://nursepass.in").rstrip("/")
    fmge_url = os.getenv("FMGE_APP_URL", "https://fmge.auraroutes.com").rstrip("/")

    fmge_sub = db.query(FMGESubscription).filter(FMGESubscription.user_id == current_user.id).first()
    np_sub = db.query(NursePassSubscription).filter(NursePassSubscription.user_id == current_user.id).first()

    aura_active = False
    aura_plan = "None"
    aura_uid = current_user.id
    if current_user.email:
        aura_prof = db.query(AuraProfile).filter(AuraProfile.email == current_user.email).first()
        if aura_prof:
            aura_uid = aura_prof.user_id
    paid_aura_orders = (
        db.query(AuraOrder)
        .filter(AuraOrder.user_id == aura_uid, AuraOrder.payment_status == "paid")
        .all()
    )
    if paid_aura_orders:
        aura_active = True
        aura_plan = f"{len(paid_aura_orders)} active service(s)"

    return {
        "success": True,
        "sso_enabled": True,
        "account_email": current_user.email,
        "products": [
            {
                "id": "fmge-ai",
                "name": "FMGE AI",
                "description": "NBE FMGE & NExT Exam Prep Platform",
                "url": fmge_url,
                "active": True,
                "plan": fmge_sub.plan_id if fmge_sub else "free",
            },
            {
                "id": "nursepass",
                "name": "NursePass",
                "description": "OET, NCLEX-RN, DHA & Nursing Licensing Prep",
                "url": nursepass_url,
                "active": bool(np_sub and (np_sub.status or "").lower() == "active" and np_sub.plan_id != "free"),
                "plan": np_sub.plan_id if np_sub else "free",
            },
            {
                "id": "aura-routes",
                "name": "Aura Routes",
                "description": "Global MBBS & Study Abroad Admissions Platform",
                "url": aura_url,
                "active": aura_active,
                "plan": aura_plan,
            },
        ],
    }


@fmge_auth_router.get("/sessions")
def list_active_sessions(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(FMGEDeviceSession)
        .filter(FMGEDeviceSession.user_id == current_user.id, FMGEDeviceSession.is_active == True)
        .order_by(FMGEDeviceSession.last_active.desc())
        .all()
    )
    return {
        "success": True,
        "sessions": [
            {
                "id": s.id,
                "device": s.device,
                "ip_address": s.ip_address,
                "location": s.location or "Verified Web Session",
                "is_active": bool(s.is_active),
                "last_active": s.last_active.isoformat() if s.last_active else None,
            }
            for s in sessions
        ],
    }


@fmge_auth_router.post("/revoke-session")
def revoke_session(
    payload: RevokeSessionPayload,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    sess = (
        db.query(FMGEDeviceSession)
        .filter(
            FMGEDeviceSession.id == payload.session_id,
            FMGEDeviceSession.user_id == current_user.id,
        )
        .first()
    )
    if not sess:
        raise HTTPException(status_code=404, detail="Device session not found.")
    sess.is_active = False
    db.commit()
    return {"success": True, "message": f"Session {payload.session_id} revoked."}
