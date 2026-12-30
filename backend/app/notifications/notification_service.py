from datetime import datetime
from typing import Any, Dict, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from ..models import Notification
from ..services.email_service import send_email
from ..services.notifications.dispatcher import dispatch_whatsapp_event


class SharedNotificationService:
    """Unified Notification Dispatcher backed by PostgreSQL, Email, and Twilio WhatsApp."""

    async def send_notification(
        self,
        db: Session,
        user_id: str,
        title: str,
        message: str,
        channel: str = "in_app",
        application_type: str = "AURA",
        priority: str = "normal",
        recipient_email: Optional[str] = None,
        recipient_phone: Optional[str] = None,
        event_type: str = "DIRECT_ALERT",
    ) -> Dict[str, Any]:
        if channel == "in_app":
            notif = Notification(
                user_id=user_id,
                type="info" if priority == "normal" else "warning",
                title=title,
                message=message,
                is_read=False,
            )
            db.add(notif)
            db.commit()
            db.refresh(notif)
            return {
                "status": "delivered",
                "notification_id": notif.id,
                "user_id": user_id,
                "channel": "in_app",
                "application_type": application_type,
                "sent_at": datetime.utcnow().isoformat(),
            }

        if channel == "email":
            if not recipient_email:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="recipient_email is required for email notifications.",
                )
            sent = send_email(recipient_email, title, f"<p>{message}</p>", raise_on_failure=True)
            return {
                "status": "delivered" if sent else "failed",
                "user_id": user_id,
                "channel": "email",
                "application_type": application_type,
                "sent_at": datetime.utcnow().isoformat(),
            }

        if channel == "whatsapp":
            if not recipient_phone:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="recipient_phone is required for WhatsApp notifications.",
                )
            wa = dispatch_whatsapp_event(
                db=db,
                user_id=user_id,
                event_type=event_type,
                payload={"student_name": title, "message": message},
                phone_number=recipient_phone,
            )
            return {
                "status": wa.status.lower() if wa else "skipped",
                "user_id": user_id,
                "channel": "whatsapp",
                "application_type": application_type,
                "sent_at": datetime.utcnow().isoformat(),
            }

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported notification channel: {channel}",
        )


shared_notification_service = SharedNotificationService()
