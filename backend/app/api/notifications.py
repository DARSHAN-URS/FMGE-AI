import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Dict, Any

from ..database import get_db
from ..auth import get_current_user, require_role, require_user_id
from ..models import (
    NotificationTemplate,
    WhatsAppNotification,
    UserNotificationPreference
)
from ..schemas import (
    WhatsAppNotificationResponse,
    NotificationTemplateResponse,
    NotificationTemplateUpdate,
    NotificationPreferenceResponse,
    NotificationPreferenceUpdate
)
from ..services.notifications.dispatcher import dispatch_whatsapp_event
from ..services.notifications.queue import process_notification_delivery, retry_failed_notifications

logger = logging.getLogger(__name__)
router = APIRouter(tags=["notifications"])


@router.post("/api/notifications/event", status_code=status.HTTP_202_ACCEPTED)
def trigger_notification_event(
    payload: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Triggers a platform notification event, compiles template variables, and dispatches via Twilio.
    """
    user_id = require_user_id(current_user)
    event_type = payload.get("event_type")
    phone = (payload.get("phone_number") or "").strip()
    variables = dict(payload.get("variables") or {})

    if not event_type or not phone:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both event_type and phone_number are required."
        )

    notif = dispatch_whatsapp_event(
        db,
        user_id=user_id,
        event_type=event_type,
        payload=variables,
        phone_number=phone
    )

    if not notif:
        return {"status": "bypassed", "detail": "Opted out or active template missing."}

    return {"status": "queued", "notification_id": notif.id, "delivery_status": notif.status}


@router.post("/api/notifications/send", response_model=WhatsAppNotificationResponse, status_code=status.HTTP_201_CREATED)
def direct_send_message(
    payload: Dict[str, Any],
    db: Session = Depends(get_db),
    admin_user: dict = Depends(require_role(["admin", "superadmin"]))
):
    """
    Admin endpoint to send a direct WhatsApp message immediately via Twilio.
    """
    phone = (payload.get("phone_number") or "").strip()
    msg_content = (payload.get("message") or "").strip()
    event = payload.get("event_type", "DIRECT_ALERT")
    target_user_id = payload.get("user_id") or admin_user.get("sub")

    if not phone or not msg_content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Phone number and message content required."
        )

    notif = WhatsAppNotification(
        user_id=target_user_id,
        event_type=event,
        phone_number=phone,
        template_name="Direct Override",
        message=msg_content,
        status="Pending"
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)

    delivered = process_notification_delivery(db, notif)
    if not delivered:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="WhatsApp delivery failed or Twilio credentials are not configured."
        )
    return notif


@router.get("/api/notifications/history", response_model=List[WhatsAppNotificationResponse])
def get_notifications_history(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Fetches the WhatsApp notification log history for the authenticated user.
    """
    user_id = require_user_id(current_user)
    return db.query(WhatsAppNotification).filter(
        WhatsAppNotification.user_id == user_id
    ).order_by(desc(WhatsAppNotification.created_at)).all()


@router.get("/api/notifications/templates", response_model=List[NotificationTemplateResponse])
def get_notification_templates(
    db: Session = Depends(get_db),
    _admin: dict = Depends(require_role(["admin", "superadmin"]))
):
    """
    Admin-only: lists all WhatsApp notification templates.
    """
    return db.query(NotificationTemplate).all()


@router.put("/api/notifications/template/{tmpl_id}", response_model=NotificationTemplateResponse)
def update_notification_template(
    tmpl_id: str,
    payload: NotificationTemplateUpdate,
    db: Session = Depends(get_db),
    _admin: dict = Depends(require_role(["admin", "superadmin"]))
):
    """
    Admin-only: edits a template body content or toggles active status.
    """
    tmpl = db.query(NotificationTemplate).filter(NotificationTemplate.id == tmpl_id).first()
    if not tmpl:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification template not found."
        )

    tmpl.template = payload.template
    tmpl.active = payload.active
    db.commit()
    db.refresh(tmpl)
    return tmpl


@router.post("/api/notifications/retry")
def trigger_retry_queue(
    db: Session = Depends(get_db),
    _admin: dict = Depends(require_role(["admin", "superadmin"]))
):
    """
    Admin-only: processes retries for failed/retry WhatsApp messages.
    """
    retry_count = retry_failed_notifications(db)
    return {"message": "Retry queue processed.", "successful_retries": retry_count}


@router.post("/api/notifications/retry/{notif_id}", response_model=WhatsAppNotificationResponse)
def retry_single_notification(
    notif_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Manually retries a specific failed notification owned by the authenticated user.
    """
    user_id = require_user_id(current_user)
    notif = db.query(WhatsAppNotification).filter(
        WhatsAppNotification.id == notif_id,
        WhatsAppNotification.user_id == user_id
    ).first()
    if not notif:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification log entry not found."
        )

    notif.status = "Pending"
    db.commit()

    delivered = process_notification_delivery(db, notif)
    if not delivered:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="WhatsApp retry failed or Twilio credentials are not configured."
        )
    return notif


# OPT-IN USER PREFERENCES ENDPOINTS
@router.get("/api/notifications/preferences", response_model=NotificationPreferenceResponse)
def get_notification_preferences(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Fetches the notification preference settings for the authenticated user.
    """
    user_id = require_user_id(current_user)
    pref = db.query(UserNotificationPreference).filter(
        UserNotificationPreference.user_id == user_id
    ).first()

    if not pref:
        pref = UserNotificationPreference(
            user_id=user_id,
            enable_whatsapp=True,
            categories=["eligibility", "payments", "sop", "documents", "consultations", "account", "general"]
        )
        db.add(pref)
        db.commit()
        db.refresh(pref)

    return pref


@router.put("/api/notifications/preferences", response_model=NotificationPreferenceResponse)
def update_notification_preferences(
    payload: NotificationPreferenceUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Updates WhatsApp enable flags and category preferences for the authenticated user.
    """
    user_id = require_user_id(current_user)
    pref = db.query(UserNotificationPreference).filter(
        UserNotificationPreference.user_id == user_id
    ).first()

    if not pref:
        pref = UserNotificationPreference(user_id=user_id)
        db.add(pref)

    pref.enable_whatsapp = payload.enable_whatsapp
    pref.categories = payload.categories
    db.commit()
    db.refresh(pref)
    return pref
