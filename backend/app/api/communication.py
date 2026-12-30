from fastapi import APIRouter, Depends, HTTPException, Query, status
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc, or_
from typing import List, Optional, Dict, Any
from ..database import SessionLocal
from ..auth import get_current_user, require_role, require_user_id
from ..models import (
    Notification, Appointment, WhatsAppNotification, EmailLog,
    SupportTicket, TicketMessage, Announcement, DownloadItem, CommunicationActivity, ContactInquiry
)

router = APIRouter(prefix="/api", tags=["Communication Center"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/inbox")
def get_unified_inbox(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Retrieve the aggregated chronological activity feed of all inbox items."""
    user_id = require_user_id(user)
    
    # Grab latest activities
    activities = db.query(CommunicationActivity).filter(
        CommunicationActivity.user_id == user_id
    ).order_by(desc(CommunicationActivity.created_at)).limit(30).all()
    
    # Grab active announcements
    announcements = db.query(Announcement).filter(Announcement.is_active == True).order_by(desc(Announcement.created_at)).limit(5).all()
    
    # Unread notifications count
    unread_notifications = db.query(Notification).filter(
        Notification.user_id == user_id,
        Notification.is_read == False
    ).count()

    # Open support tickets count
    open_tickets = db.query(SupportTicket).filter(
        SupportTicket.user_id == user_id,
        SupportTicket.status.in_(["Open", "InProgress"])
    ).count()

    return {
        "activities": activities,
        "announcements": announcements,
        "unread_notifications_count": unread_notifications,
        "open_tickets_count": open_tickets
    }

@router.get("/notifications")
def get_notifications(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """List all notifications."""
    user_id = require_user_id(user)
    return db.query(Notification).filter(Notification.user_id == user_id).order_by(desc(Notification.created_at)).all()

@router.put("/notifications/read")
def mark_notifications_read(payload: Optional[Dict[str, Any]] = None, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Mark all or specific notifications as read."""
    user_id = require_user_id(user)
    notif_id = payload.get("notification_id") if payload else None

    if notif_id:
        n = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == user_id).first()
        if n:
            n.is_read = True
            db.commit()
    else:
        db.query(Notification).filter(Notification.user_id == user_id).update({Notification.is_read: True})
        db.commit()

    return {"status": "success"}

@router.get("/emails")
def get_emails(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """List transactional email history log."""
    user_id = require_user_id(user)
    return db.query(EmailLog).filter(EmailLog.user_id == user_id).order_by(desc(EmailLog.created_at)).all()

@router.get("/whatsapp")
def get_whatsapp(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """List WhatsApp message logs."""
    user_id = require_user_id(user)
    return db.query(WhatsAppNotification).filter(WhatsAppNotification.user_id == user_id).order_by(desc(WhatsAppNotification.created_at)).all()

@router.post("/whatsapp/{id}/retry")
def retry_failed_whatsapp(id: str, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Retries sending a failed WhatsApp message via the real Twilio delivery queue."""
    from ..services.notifications.queue import process_notification_delivery

    user_id = require_user_id(user)
    wa = db.query(WhatsAppNotification).filter(WhatsAppNotification.id == id, WhatsAppNotification.user_id == user_id).first()
    
    if not wa:
        raise HTTPException(status_code=404, detail="WhatsApp message log not found")
        
    if wa.status not in ("Failed", "Retry"):
        raise HTTPException(status_code=400, detail="Only failed messages can be retried")

    wa.status = "Pending"
    wa.retry_count = (wa.retry_count or 0) + 1
    wa.updated_at = datetime.utcnow()
    db.commit()

    delivered = process_notification_delivery(db, wa)
    db.refresh(wa)
    if not delivered:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="WhatsApp retry failed or Twilio credentials are not configured."
        )

    return {"status": "success", "message": "Message retry dispatched successfully", "data": wa}

@router.get("/support")
def get_support_tickets(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """List user support tickets."""
    user_id = require_user_id(user)
    return db.query(SupportTicket).filter(SupportTicket.user_id == user_id).order_by(desc(SupportTicket.created_at)).all()

@router.post("/support")
def create_support_ticket(payload: Dict[str, Any], user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Open a new support ticket."""
    user_id = require_user_id(user)
    title = payload.get("title")
    category = payload.get("category", "General")
    priority = payload.get("priority", "Medium")
    initial_message = payload.get("message")

    if not title or not initial_message:
        raise HTTPException(status_code=400, detail="Missing title or message body")

    ticket = SupportTicket(
        user_id=user_id,
        title=title,
        category=category,
        priority=priority,
        status="Open"
    )
    db.add(ticket)
    db.flush()

    msg = TicketMessage(
        ticket_id=ticket.id,
        sender_id=user_id,
        sender_role="student",
        message=initial_message
    )
    db.add(msg)
    db.commit()
    db.refresh(ticket)

    try:
        from ..services.communication_service import log_activity
        log_activity(db, user_id, "ticket", f"New Ticket: {title}", ticket.id)
    except Exception:
        db.rollback()

    return ticket

@router.get("/support/{id}")
def get_support_ticket_details(id: str, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """View support ticket messages thread."""
    user_id = require_user_id(user)
    ticket = db.query(SupportTicket).filter(SupportTicket.id == id, SupportTicket.user_id == user_id).first()
    
    if not ticket:
        raise HTTPException(status_code=404, detail="Support ticket not found")
        
    messages = db.query(TicketMessage).filter(TicketMessage.ticket_id == id).order_by(TicketMessage.created_at).all()
    
    return {
        "ticket": ticket,
        "messages": messages
    }

@router.post("/support/{id}/message")
def reply_to_ticket(id: str, payload: Dict[str, Any], user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Send reply message on support ticket."""
    user_id = require_user_id(user)
    message_text = payload.get("message")
    
    if not message_text:
        raise HTTPException(status_code=400, detail="Message body is required")
        
    ticket = db.query(SupportTicket).filter(SupportTicket.id == id, SupportTicket.user_id == user_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Support ticket not found")
        
    if ticket.status == "Closed":
        ticket.status = "Open"
        
    msg = TicketMessage(
        ticket_id=id,
        sender_id=user_id,
        sender_role="student",
        message=message_text
    )
    db.add(msg)
    ticket.updated_at = datetime.utcnow()
    db.commit()
    
    return msg

@router.put("/support/{id}")
def update_ticket_status(id: str, payload: Dict[str, Any], user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Close or resolve support ticket status."""
    user_id = require_user_id(user)
    status_val = payload.get("status")

    if status_val not in ["Resolved", "Closed"]:
        raise HTTPException(status_code=400, detail="Invalid status transition")

    ticket = db.query(SupportTicket).filter(SupportTicket.id == id, SupportTicket.user_id == user_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket.status = status_val
    ticket.updated_at = datetime.utcnow()
    db.commit()
    
    return ticket

@router.get("/downloads")
def get_downloadable_files(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Retrieve downloadable reports/invoices catalog."""
    user_id = require_user_id(user)
    return db.query(DownloadItem).filter(DownloadItem.user_id == user_id).order_by(desc(DownloadItem.created_at)).all()

@router.get("/appointments")
def get_appointments(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Retrieve the consultations schedule bookings."""
    user_id = require_user_id(user)
    return db.query(Appointment).filter(Appointment.user_id == user_id).order_by(desc(Appointment.date_time)).all()

@router.post("/contact", status_code=status.HTTP_201_CREATED)
def submit_public_contact_inquiry(payload: Dict[str, Any], db: Session = Depends(get_db)):
    """Persists public Contact page inquiries in DB and notifies support via email when configured."""
    import os
    from ..config import settings
    from ..services.email_service import send_email

    name = (payload.get("name") or "").strip()
    email = (payload.get("email") or "").strip()
    phone = (payload.get("phone") or "").strip() or None
    subject = (payload.get("subject") or "General Support Inquiry").strip()
    message = (payload.get("message") or "").strip()

    if not name or not email or not message:
        raise HTTPException(status_code=400, detail="Name, email, and message are required.")

    inquiry = ContactInquiry(
        name=name,
        email=email,
        phone=phone,
        subject=subject,
        message=message,
        status="received",
    )
    db.add(inquiry)
    db.commit()
    db.refresh(inquiry)

    support_to = (settings.support_email or os.getenv("SUPPORT_EMAIL") or "info@auraroutes.com").strip()
    html_body = (
        f"<h3>New Website Contact Inquiry ({inquiry.id})</h3>"
        f"<p><strong>Name:</strong> {name}</p>"
        f"<p><strong>Email:</strong> {email}</p>"
        f"<p><strong>Phone:</strong> {phone or 'N/A'}</p>"
        f"<p><strong>Topic:</strong> {subject}</p>"
        f"<p><strong>Message:</strong><br/>{message}</p>"
    )
    dispatched = send_email(support_to, f"[Contact Inquiry] {subject} — {name}", html_body)
    if dispatched:
        inquiry.email_dispatched = True
        db.commit()
        db.refresh(inquiry)

    return {
        "status": "received",
        "id": inquiry.id,
        "email_dispatched": inquiry.email_dispatched,
        "created_at": inquiry.created_at,
    }

@router.get("/announcements")
def get_global_announcements(db: Session = Depends(get_db)):
    """List active announcements."""
    return db.query(Announcement).filter(Announcement.is_active == True).order_by(desc(Announcement.created_at)).all()


@router.get("/public/metrics")
def get_public_platform_metrics(db: Session = Depends(get_db)):
    """Returns genuine aggregated PostgreSQL metrics for homepage and Explorer charts."""
    from sqlalchemy import func
    from ..models import (
        University,
        Scholarship,
        Service,
        EligibilityRequest,
        ExplorerCountry,
        ExplorerUniversity,
        ExplorerCourse,
    )

    universities_count = db.query(ExplorerUniversity).filter(ExplorerUniversity.is_active == True).count() or db.query(University).count()
    courses_count = db.query(ExplorerCourse).filter(ExplorerCourse.is_active == True).count()
    countries_count = db.query(ExplorerCountry).filter(ExplorerCountry.is_active == True).count()
    scholarships_count = db.query(Scholarship).count()
    services_count = db.query(Service).filter(Service.active == True).count()
    checks_started = db.query(EligibilityRequest).count()
    checks_completed = db.query(EligibilityRequest).filter(EligibilityRequest.status == "completed").count()

    country_rows = (
        db.query(ExplorerUniversity.country, func.count(ExplorerUniversity.id))
        .filter(ExplorerUniversity.is_active == True)
        .group_by(ExplorerUniversity.country)
        .all()
    )
    if not country_rows:
        country_rows = (
            db.query(University.country, func.count(University.id))
            .group_by(University.country)
            .all()
        )
    country_breakdown = sorted(
        [{"country": c, "count": cnt} for c, cnt in country_rows if c],
        key=lambda x: x["count"],
        reverse=True,
    )

    return {
        "verified_universities": universities_count,
        "available_courses": courses_count,
        "countries_supported": countries_count,
        "active_scholarships": scholarships_count,
        "active_services": services_count,
        "eligibility_checks_started": checks_started,
        "eligibility_checks_completed": checks_completed,
        "country_breakdown": country_breakdown,
    }


@router.delete("/notifications/{notif_id}")
def delete_notification(
    notif_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Deletes a notification record owned by the authenticated user.
    Registered after all literal /api/notifications/* routes to avoid wildcard shadowing.
    """
    user_id = require_user_id(current_user)
    notif = db.query(Notification).filter(
        Notification.id == notif_id,
        Notification.user_id == user_id
    ).first()
    if not notif:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found."
        )
    db.delete(notif)
    db.commit()
    return {"message": "Notification deleted successfully."}
