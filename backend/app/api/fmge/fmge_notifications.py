from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...database import get_db
from ...models_fmge import FMGEContactLead, FMGENotification, FMGEUserProfile
from .fmge_auth import get_fmge_current_user

fmge_notifications_router = APIRouter(prefix="/notifications", tags=["FMGE AI Notifications & Inbox"])


class PreferencesUpdateRequest(BaseModel):
    email_notifications: Optional[bool] = None
    whatsapp_notifications: Optional[bool] = None
    study_reminders: Optional[bool] = None
    ai_notifications: Optional[bool] = None
    quiet_hours_start: Optional[str] = None
    quiet_hours_end: Optional[str] = None


class QuickReplyRequest(BaseModel):
    notification_id: Optional[str] = None
    message: str


@fmge_notifications_router.get("/list")
def list_notifications(
    category: Optional[str] = None,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(FMGENotification).filter(FMGENotification.user_id == current_user.id)
    if category and category.lower() != "all":
        query = query.filter(FMGENotification.category == category)
    items = query.order_by(FMGENotification.created_at.desc()).all()

    return {
        "success": True,
        "unread_count": sum(1 for n in items if not n.read),
        "notifications": [
            {
                "id": n.id,
                "category": n.category,
                "priority": n.priority,
                "title": n.title,
                "body": n.body,
                "action_url": n.action_url,
                "read": bool(n.read),
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in items
        ],
    }


@fmge_notifications_router.post("/{id}/mark-read")
def mark_notification_read(
    id: str,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    notif = (
        db.query(FMGENotification)
        .filter(FMGENotification.id == id, FMGENotification.user_id == current_user.id)
        .first()
    )
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found.")
    notif.read = True
    db.commit()
    return {"success": True, "id": notif.id, "read": True}


@fmge_notifications_router.post("/mark-all-read")
def mark_all_notifications_read(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    db.query(FMGENotification).filter(
        FMGENotification.user_id == current_user.id,
        FMGENotification.read == False,
    ).update({"read": True})
    db.commit()
    return {"success": True, "message": "All notifications marked as read."}


@fmge_notifications_router.get("/preferences")
def get_notification_preferences(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
):
    return {
        "success": True,
        "preferences": {
            "email_notifications": bool(current_user.email_notifications),
            "whatsapp_notifications": bool(current_user.whatsapp_notifications),
            "study_reminders": bool(current_user.study_reminders),
            "ai_notifications": bool(current_user.ai_notifications),
            "quiet_hours_start": current_user.quiet_hours_start or "22:00",
            "quiet_hours_end": current_user.quiet_hours_end or "06:00",
        },
    }


@fmge_notifications_router.put("/preferences")
def update_notification_preferences(
    payload: PreferencesUpdateRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    if payload.email_notifications is not None:
        current_user.email_notifications = payload.email_notifications
    if payload.whatsapp_notifications is not None:
        current_user.whatsapp_notifications = payload.whatsapp_notifications
    if payload.study_reminders is not None:
        current_user.study_reminders = payload.study_reminders
    if payload.ai_notifications is not None:
        current_user.ai_notifications = payload.ai_notifications
    if payload.quiet_hours_start is not None:
        current_user.quiet_hours_start = payload.quiet_hours_start
    if payload.quiet_hours_end is not None:
        current_user.quiet_hours_end = payload.quiet_hours_end
    db.commit()
    return get_notification_preferences(current_user=current_user)


@fmge_notifications_router.post("/quick-reply")
def send_quick_reply(
    payload: QuickReplyRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="Reply message cannot be empty.")

    ticket_id = f"MSG-{uuid.uuid4().hex[:8].upper()}"
    db.add(
        FMGEContactLead(
            ticket_id=ticket_id,
            name=current_user.full_name,
            email=current_user.email,
            phone=current_user.phone,
            medical_college=current_user.medical_college,
            country_of_study=current_user.country_of_study,
            message=f"[Notification Reply {payload.notification_id or 'general'}] {payload.message.strip()}",
        )
    )
    db.commit()
    return {"success": True, "ticket_id": ticket_id, "message": "Reply recorded and routed to academic faculty."}
