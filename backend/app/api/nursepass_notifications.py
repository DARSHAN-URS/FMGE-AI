from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from ..database import get_db
from .nursepass_auth import get_current_user, require_role
from ..models_nursepass import (
    NursePassUserProfile,
    NursePassNotificationItem,
    NursePassNotificationPreference,
    NursePassAnnouncement,
)

router = APIRouter(prefix="/api/v1/nursepass/notifications", tags=["NursePass Notifications & Communication"])


class UpdatePreferencesPayload(BaseModel):
    study_reminders: bool = True
    mock_results: bool = True
    ai_evaluations: bool = True
    subscription_alerts: bool = True
    email_enabled: bool = True
    whatsapp_enabled: bool = True
    marketing_enabled: bool = False


class BroadcastAnnouncementPayload(BaseModel):
    title: str
    content: str
    category: str = "General Announcement"
    priority: str = "Normal"
    target_audience: str = "all"


@router.get("")
def get_notifications_stream(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches real notifications stream for the authenticated user."""
    notifs = (
        db.query(NursePassNotificationItem)
        .filter(NursePassNotificationItem.user_id == current_user.id)
        .order_by(NursePassNotificationItem.created_at.desc())
        .all()
    )
    unread_count = (
        db.query(NursePassNotificationItem)
        .filter(
            NursePassNotificationItem.user_id == current_user.id,
            NursePassNotificationItem.is_read == False,
        )
        .count()
    )
    return {"status": "success", "notifications": notifs, "unread_count": unread_count}


@router.post("/mark-read/{notification_id}")
def mark_notification_read(
    notification_id: int,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Marks a single owned notification as read."""
    notif = (
        db.query(NursePassNotificationItem)
        .filter(
            NursePassNotificationItem.id == notification_id,
            NursePassNotificationItem.user_id == current_user.id,
        )
        .first()
    )
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.is_read = True
    db.commit()
    return {"status": "success"}


@router.post("/mark-all-read")
def mark_all_notifications_read(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Marks all notifications for current user as read."""
    db.query(NursePassNotificationItem).filter(
        NursePassNotificationItem.user_id == current_user.id
    ).update({"is_read": True})
    db.commit()
    return {"status": "success"}


@router.get("/preferences")
def get_notification_preferences(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches or initializes notification channel preferences."""
    pref = (
        db.query(NursePassNotificationPreference)
        .filter(NursePassNotificationPreference.user_id == current_user.id)
        .first()
    )
    if not pref:
        pref = NursePassNotificationPreference(user_id=current_user.id)
        db.add(pref)
        db.commit()
        db.refresh(pref)

    return {"status": "success", "preferences": pref}


@router.post("/preferences")
def update_notification_preferences(
    req: UpdatePreferencesPayload,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Updates candidate channel delivery preferences."""
    pref = (
        db.query(NursePassNotificationPreference)
        .filter(NursePassNotificationPreference.user_id == current_user.id)
        .first()
    )
    if not pref:
        pref = NursePassNotificationPreference(user_id=current_user.id)
        db.add(pref)

    pref.study_reminders = req.study_reminders
    pref.mock_results = req.mock_results
    pref.ai_evaluations = req.ai_evaluations
    pref.subscription_alerts = req.subscription_alerts
    pref.email_enabled = req.email_enabled
    pref.whatsapp_enabled = req.whatsapp_enabled
    pref.marketing_enabled = req.marketing_enabled

    db.commit()
    db.refresh(pref)
    return {"status": "success", "preferences": pref}


@router.post("/broadcast")
def broadcast_announcement(
    req: BroadcastAnnouncementPayload,
    current_user: NursePassUserProfile = Depends(require_role(["platform_admin", "institution_admin"])),
    db: Session = Depends(get_db),
):
    """Admin-only endpoint to broadcast platform announcements."""
    ann = NursePassAnnouncement(
        title=req.title,
        content=req.content,
        category=req.category,
        priority=req.priority,
        target_audience=req.target_audience,
    )
    db.add(ann)
    db.commit()
    db.refresh(ann)
    return {"status": "success", "announcement": ann}


@router.delete("/{notification_id}")
def delete_notification(
    notification_id: int,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Deletes a single owned notification item."""
    deleted = (
        db.query(NursePassNotificationItem)
        .filter(
            NursePassNotificationItem.id == notification_id,
            NursePassNotificationItem.user_id == current_user.id,
        )
        .delete()
    )
    db.commit()
    if not deleted:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"status": "success"}
