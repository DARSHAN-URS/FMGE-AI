import base64
import json
import logging
import os
import urllib.parse
import urllib.request
from typing import Optional
from sqlalchemy.orm import Session

from ...config import settings
from ...models import WhatsAppNotification

logger = logging.getLogger(__name__)

MAX_RETRIES = 3


def send_twilio_whatsapp(to_number: str, message_body: str) -> str:
    """
    Sends a real WhatsApp message via Twilio's REST API.
    Raises RuntimeError when Twilio credentials are missing or upstream rejects the request.
    """
    account_sid = (settings.twilio_account_sid or os.getenv("TWILIO_ACCOUNT_SID") or "").strip()
    auth_token = (settings.twilio_auth_token or os.getenv("TWILIO_AUTH_TOKEN") or "").strip()
    from_number = (
        settings.twilio_whatsapp_number
        or os.getenv("TWILIO_WHATSAPP_NUMBER")
        or ""
    ).strip()

    if not account_sid or not auth_token or not from_number:
        raise RuntimeError(
            "Twilio WhatsApp credentials (TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_NUMBER) are not configured."
        )

    formatted_from = from_number if from_number.startswith("whatsapp:") else f"whatsapp:{from_number}"
    to_formatted = to_number if to_number.startswith("whatsapp:") else f"whatsapp:{to_number}"

    url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
    data = urllib.parse.urlencode({
        "From": formatted_from,
        "To": to_formatted,
        "Body": message_body,
    }).encode("utf-8")

    req = urllib.request.Request(url, data=data, method="POST")
    auth_b64 = base64.b64encode(f"{account_sid}:{auth_token}".encode("utf-8")).decode("utf-8")
    req.add_header("Authorization", f"Basic {auth_b64}")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            sid = res_data.get("sid")
            if not sid:
                raise RuntimeError("Twilio API did not return a message SID.")
            return sid
    except Exception as err:
        logger.error(f"Twilio API request failed: {str(err)}")
        raise


def process_notification_delivery(db: Session, notification: WhatsAppNotification) -> bool:
    """
    Executes WhatsApp delivery via Twilio and records genuine delivery status.
    Never sets fake Sent status or synthetic message IDs when credentials are absent.
    """
    logger.info(f"Processing delivery for WhatsApp Notification: {notification.id}")
    notification.status = "Processing"
    db.commit()

    try:
        provider_id = send_twilio_whatsapp(notification.phone_number, notification.message)
        notification.status = "Sent"
        notification.provider_message_id = provider_id
        db.commit()
        return True
    except RuntimeError as config_err:
        logger.error(f"WhatsApp delivery unconfigured/rejected: {str(config_err)}")
        notification.status = "Failed"
        db.commit()
        return False
    except Exception as e:
        logger.error(f"WhatsApp delivery failed: {str(e)}")
        notification.retry_count += 1
        notification.status = "Retry" if notification.retry_count <= MAX_RETRIES else "Failed"
        db.commit()
        return False


def retry_failed_notifications(db: Session) -> int:
    """
    Processes all notifications marked 'Retry' and returns the count successfully delivered.
    """
    retries = db.query(WhatsAppNotification).filter(
        WhatsAppNotification.status == "Retry"
    ).all()

    success_count = 0
    for notif in retries:
        if process_notification_delivery(db, notif):
            success_count += 1
    return success_count
