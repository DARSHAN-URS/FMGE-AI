import logging
import re
from typing import Optional
from sqlalchemy.orm import Session

from ...models import NotificationTemplate, WhatsAppNotification, UserNotificationPreference

logger = logging.getLogger(__name__)

EVENT_CATEGORY_MAP = {
    "ELIGIBILITY_COMPLETED": "eligibility",
    "PAYMENT_SUCCESS": "payments",
    "PAYMENT_FAILED": "payments",
    "SOP_GENERATED": "sop",
    "DOCUMENT_CHECK_COMPLETED": "documents",
    "CONSULTATION_BOOKED": "consultations",
    "CONSULTATION_REMINDER": "consultations",
    "STUDENT_REGISTERED": "account",
}


def dispatch_whatsapp_event(
    db: Session,
    user_id: str,
    event_type: str,
    payload: dict,
    phone_number: Optional[str] = None,
) -> Optional[WhatsAppNotification]:
    """
    Checks user opt-in preferences, interpolates template variables, logs the notification,
    and executes real Twilio delivery when a destination phone number is available.
    """
    if not phone_number or not str(phone_number).strip():
        logger.info(f"Skipping WhatsApp dispatch for {event_type}: no recipient phone number.")
        return None

    logger.info(f"Dispatching event: {event_type} for user: {user_id}")

    pref = db.query(UserNotificationPreference).filter(
        UserNotificationPreference.user_id == user_id
    ).first()

    category = EVENT_CATEGORY_MAP.get(event_type, "general")
    if pref:
        if not pref.enable_whatsapp:
            logger.info(f"Bypassing dispatch. WhatsApp disabled for user {user_id}")
            return None
        if category not in pref.categories:
            logger.info(f"Bypassing dispatch. User opted out of category: {category}")
            return None

    tmpl = db.query(NotificationTemplate).filter(
        NotificationTemplate.event == event_type,
        NotificationTemplate.active == True,
    ).first()
    if not tmpl:
        logger.warning(f"Active notification template for event {event_type} not found.")
        return None

    message = tmpl.template
    for key, val in payload.items():
        message = message.replace(f"{{{{{key}}}}}", str(val))
    message = re.sub(r"\{\{.*?\}\}", "", message)

    notif = WhatsAppNotification(
        user_id=user_id,
        event_type=event_type,
        phone_number=phone_number.strip(),
        template_name=tmpl.name,
        message=message,
        status="Pending",
        retry_count=0,
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)

    from .queue import process_notification_delivery
    process_notification_delivery(db, notif)
    return notif
