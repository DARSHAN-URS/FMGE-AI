import os
import logging
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Optional
import json

from ..config import settings
from ..database import get_db
from ..auth import get_current_user, require_user_id
from ..models import Service, Order, Payment, EligibilityRequest
from ..services.notifications.dispatcher import dispatch_whatsapp_event
from ..schemas import (
    ServiceResponse,
    OrderCreate,
    OrderResponse,
    PaymentVerify,
    PaymentResponse,
    PaginatedPaymentsResponse
)
from ..services.payment_service import (
    create_order_transaction,
    verify_payment_signature_and_log
)
from ..rate_limiter import rate_limit


logger = logging.getLogger(__name__)
router = APIRouter(tags=["payments"])

@router.get("/api/services", response_model=List[ServiceResponse])
def get_services(db: Session = Depends(get_db)):
    """
    Returns all active services from the dynamic catalog database.
    """
    return db.query(Service).filter(Service.active == True).order_by(Service.display_order).all()

@router.get("/api/services/{slug}", response_model=ServiceResponse)
def get_service_by_slug(slug: str, db: Session = Depends(get_db)):
    """
    Returns details for a specific service slug.
    """
    service = db.query(Service).filter(Service.slug == slug, Service.active == True).first()
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service package not found."
        )
    return service

@router.get("/api/payment/config")
def get_payment_gateway_config():
    """Returns the configured public Razorpay Key ID (never secret) or HTTP 503 if unconfigured."""
    rzp_id = (settings.razorpay_key_id or os.getenv("RAZORPAY_KEY_ID") or "").strip()
    if not rzp_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Razorpay checkout is not configured on the server."
        )
    return {"razorpay_key_id": rzp_id}


@router.post("/api/payment/create-order", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_payment_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    _rl: None = Depends(rate_limit(limit=20, window_seconds=60))
):
    """
    Prepares a transaction checkout by generating a real Razorpay Order and saving a pending record in DB.
    """
    user_id = require_user_id(current_user)
    service = db.query(Service).filter(Service.id == payload.service_id, Service.active == True).first()
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requested service package is unavailable."
        )

    try:
        db_order = create_order_transaction(db, service, user_id)
        return db_order
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to generate transaction order: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to initiate transaction. Please try again."
        )

@router.post("/api/payment/verify", response_model=PaymentResponse)
def verify_payment(
    payload: PaymentVerify,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Verifies the Razorpay payment signature and logs the payment as captured.
    """
    user_id = require_user_id(current_user)
    order_check = db.query(Order).filter(Order.razorpay_order_id == payload.razorpay_order_id).first()
    if not order_check:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    if order_check.user_id and order_check.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied for this order.")

    try:
        db_payment = verify_payment_signature_and_log(
            db=db,
            order_id=payload.razorpay_order_id,
            payment_id=payload.razorpay_payment_id,
            signature=payload.razorpay_signature,
            billing_name=payload.billing_name,
            email=payload.email
        )

        # Trigger Journey Automation
        try:
            from ..services.journey_automation import JourneyAutomationService
            if db_payment.order and db_payment.order.user_id:
                JourneyAutomationService.on_payment_completed(
                    db=db,
                    user_id=db_payment.order.user_id,
                    service_slug=db_payment.order.service.slug
                )
        except Exception as journey_err:
            logger.error(f"Failed to trigger payment completion automation: {str(journey_err)}")

        # Dispatch WhatsApp Notification only if user has a phone recorded
        try:
            profile = db.query(EligibilityRequest).filter(EligibilityRequest.email == payload.email).first()
            if profile and profile.phone and db_payment.order and db_payment.order.user_id:
                dispatch_whatsapp_event(
                    db=db,
                    user_id=db_payment.order.user_id,
                    event_type="PAYMENT_SUCCESS",
                    payload={
                        "student_name": payload.billing_name,
                        "amount": f"Rs {db_payment.amount}",
                        "service_name": db_payment.order.service.title
                    },
                    phone_number=profile.phone
                )
        except Exception as dispatch_err:
            logger.error(f"Failed to auto-dispatch WhatsApp notification: {str(dispatch_err)}")

        return db_payment
    except HTTPException:
        raise
    except ValueError as val_err:
        logger.error(f"Payment validation failed: {str(val_err)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err)
        )
    except Exception as e:
        logger.error(f"Unexpected payment verification failure: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while verifying the payment."
        )

@router.post("/api/payment/webhook", status_code=status.HTTP_200_OK)
async def handle_payment_webhook(request: Request, db: Session = Depends(get_db)):
    """
    Asynchronous Webhook endpoint listening for events from Razorpay to guarantee consistency.
    """
    body_bytes = await request.body()
    signature = request.headers.get("X-Razorpay-Signature") or ""
    
    logger.info("Webhook received from Razorpay.")
    
    import os
    import hmac
    import hashlib
    
    webhook_secret = (settings.razorpay_webhook_secret or os.getenv("RAZORPAY_WEBHOOK_SECRET") or "").strip()

    if not webhook_secret:
        logger.critical("RAZORPAY_WEBHOOK_SECRET is not configured. Rejecting webhook request.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Webhook verification is not configured on server."
        )

    try:
        expected_signature = hmac.new(
            webhook_secret.encode("utf-8"),
            body_bytes,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(expected_signature, signature):
            logger.error("Razorpay webhook signature verification failed.")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid webhook signature."
            )
        logger.info("Razorpay webhook signature verified successfully.")
    except HTTPException:
        raise
    except Exception as sig_err:
        logger.error(f"Error checking webhook signature: {str(sig_err)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Signature validation failed."
        )

    # Decode and parse the event payload
    try:
        event_data = json.loads(body_bytes.decode("utf-8"))
        event_type = event_data.get("event")
        
        logger.info(f"Processing Razorpay webhook event: {event_type}")
        
        if event_type == "payment.captured":
            payment_payload = event_data["payload"]["payment"]["entity"]
            order_id = payment_payload["order_id"]
            payment_id = payment_payload["id"]
            
            # Retrieve order
            db_order = db.query(Order).filter(Order.razorpay_order_id == order_id).first()
            if db_order and db_order.payment_status != "paid":
                logger.info(f"Webhook transitioning Order {db_order.id} status to 'paid'")
                db_order.payment_status = "paid"
                
                # Check if payment record already logged
                payment_exists = db.query(Payment).filter(Payment.razorpay_payment_id == payment_id).first()
                if not payment_exists:
                    receipt_no = f"INV_{payment_id.upper()}"
                    db_payment = Payment(
                        order_id=db_order.id,
                        razorpay_payment_id=payment_id,
                        razorpay_signature="WEBHOOK_VERIFIED",
                        amount=db_order.amount,
                        payment_method=payment_payload.get("method", "Webhook"),
                        status="captured",
                        receipt_number=receipt_no
                    )
                    db.add(db_payment)
                db.commit()
                
                # Dispatch Webhook Payment Success Notification if phone present
                try:
                    email = payment_payload.get("email")
                    profile = db.query(EligibilityRequest).filter(EligibilityRequest.email == email).first() if email else None
                    phone = profile.phone if (profile and profile.phone) else payment_payload.get("contact")
                    if phone and db_order.user_id:
                        dispatch_whatsapp_event(
                            db=db,
                            user_id=db_order.user_id,
                            event_type="PAYMENT_SUCCESS",
                            payload={
                                "student_name": payment_payload.get("billing_address", {}).get("name") or (profile.full_name if profile else "Student"),
                                "amount": f"Rs {db_order.amount}",
                                "service_name": db_order.service.title
                            },
                            phone_number=phone
                        )
                except Exception as dispatch_err:
                    logger.error(f"Failed to webhook-dispatch WhatsApp notification: {str(dispatch_err)}")
                
        elif event_type == "payment.failed":
            payment_payload = event_data["payload"]["payment"]["entity"]
            order_id = payment_payload.get("order_id")
            if order_id:
                db_order = db.query(Order).filter(Order.razorpay_order_id == order_id).first()
                if db_order:
                    logger.warning(f"Webhook transition Order {db_order.id} status to 'failed'")
                    db_order.payment_status = "failed"
                    db.commit()
                    
                    # Dispatch Webhook Payment Failed Notification if phone present
                    try:
                        email = payment_payload.get("email")
                        profile = db.query(EligibilityRequest).filter(EligibilityRequest.email == email).first() if email else None
                        phone = profile.phone if (profile and profile.phone) else payment_payload.get("contact")
                        if phone and db_order.user_id:
                            dispatch_whatsapp_event(
                                db=db,
                                user_id=db_order.user_id,
                                event_type="PAYMENT_FAILED",
                                payload={
                                    "student_name": profile.full_name if profile else "Student",
                                    "amount": f"Rs {db_order.amount}",
                                    "service_name": db_order.service.title
                                },
                                phone_number=phone
                            )
                    except Exception as dispatch_err:
                        logger.error(f"Failed to webhook-dispatch fail WhatsApp notification: {str(dispatch_err)}")

        return {"status": "event processed"}
    except Exception as e:
        logger.error(f"Error handling webhook event: {str(e)}")
        return {"status": "error", "message": str(e)}

@router.get("/api/orders/{order_id}", response_model=OrderResponse)
def get_order_by_id(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Fetches the details of an order by ID for its authenticated owner.
    """
    user_id = require_user_id(current_user)
    db_order = db.query(Order).filter(Order.id == order_id).first()
    if not db_order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found."
        )
    if db_order.user_id and db_order.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied for this order."
        )
    return db_order

@router.get("/api/payments/history", response_model=PaginatedPaymentsResponse)
def get_payment_history(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Fetches transaction payment audit logs owned by the authenticated user.
    """
    user_id = require_user_id(current_user)
    query = db.query(Payment).join(Order).filter(Order.user_id == user_id)
    total = query.count()
    pages = (total + limit - 1) // limit if total > 0 else 0
    offset = (page - 1) * limit
    
    payments = query.order_by(desc(Payment.transaction_date)).offset(offset).limit(limit).all()

    return PaginatedPaymentsResponse(
        total=total,
        page=page,
        limit=limit,
        pages=pages,
        payments=payments
    )
