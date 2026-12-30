from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta
import uuid

from ..database import get_db
from .nursepass_auth import get_current_user
from ..models_nursepass import (
    NursePassUserProfile,
    NursePassPricingPlan,
    NursePassSubscription,
    NursePassTransaction,
    NursePassCoupon,
    NursePassInvoice,
    NursePassRefundRequest,
)
from ..payments.payment_service import shared_payment_service
from ..services.nursepass_service import seed_nursepass_data

router = APIRouter(prefix="/api/v1/nursepass/payments", tags=["NursePass Payments & Subscriptions"])


class CreateOrderRequest(BaseModel):
    plan_id: str
    billing_cycle: str = "annual"
    coupon_code: Optional[str] = None


class VerifyPaymentRequest(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


class ApplyCouponRequest(BaseModel):
    coupon_code: Optional[str] = None
    code: Optional[str] = None
    plan_id: str = "premium"


class RequestRefundPayload(BaseModel):
    transaction_id: str
    reason: str


@router.get("/plans")
def get_pricing_plans(db: Session = Depends(get_db)):
    """Fetches active subscription plans from the database."""
    seed_nursepass_data(db)
    plans = db.query(NursePassPricingPlan).all()
    return {"status": "success", "plans": plans}


@router.post("/create-order")
async def create_razorpay_order(
    req: CreateOrderRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Creates a live Razorpay order for paid plans or activates free tier."""
    seed_nursepass_data(db)
    plan = db.query(NursePassPricingPlan).filter(NursePassPricingPlan.plan_id == req.plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Subscription plan not found")

    if req.plan_id == "free":
        sub = db.query(NursePassSubscription).filter(NursePassSubscription.user_id == current_user.id).first()
        if not sub:
            sub = NursePassSubscription(user_id=current_user.id, plan_id="free", status="active")
            db.add(sub)
        else:
            sub.plan_id = "free"
            sub.status = "active"
        db.commit()
        return {"status": "success", "plan_id": "free", "message": "Free plan activated"}

    unit_price = plan.annual_price if req.billing_cycle == "annual" else plan.monthly_price
    raw_price = round(unit_price * 12, 2) if req.billing_cycle == "annual" else unit_price
    final_price = raw_price

    if req.coupon_code:
        coupon = (
            db.query(NursePassCoupon)
            .filter(
                NursePassCoupon.code == req.coupon_code.upper(),
                NursePassCoupon.is_active == True,
            )
            .first()
        )
        if not coupon:
            raise HTTPException(status_code=400, detail="Invalid or expired promo coupon code")
        if coupon.discount_percent > 0:
            final_price = raw_price * (1 - coupon.discount_percent / 100.0)
        elif coupon.discount_flat > 0:
            final_price = max(0.0, raw_price - coupon.discount_flat)

    final_price = round(final_price, 2)
    order = await shared_payment_service.create_razorpay_order(
        user_id=current_user.id,
        plan_id=req.plan_id,
        amount=final_price,
        currency=plan.currency or "USD",
        application_type="NURSEPASS",
        coupon_code=req.coupon_code,
    )

    transaction = NursePassTransaction(
        order_id=order["order_id"],
        user_id=current_user.id,
        plan_id=req.plan_id,
        amount=final_price,
        currency=order.get("currency", plan.currency or "USD"),
        status="created",
    )
    db.add(transaction)
    db.commit()

    return {
        "status": "success",
        "order_id": order["order_id"],
        "plan_id": req.plan_id,
        "plan_name": plan.name,
        "amount": final_price,
        "amount_in_subunits": max(100, int(round(final_price * 100))),
        "currency": order["currency"],
        "razorpay_key_id": order["razorpay_key_id"],
    }


@router.post("/verify-payment")
async def verify_payment_signature(
    req: VerifyPaymentRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Verifies Razorpay HMAC signature, activates subscription, and records invoice."""
    tx = (
        db.query(NursePassTransaction)
        .filter(
            NursePassTransaction.order_id == req.razorpay_order_id,
            NursePassTransaction.user_id == current_user.id,
        )
        .first()
    )
    if not tx:
        raise HTTPException(status_code=404, detail="Order transaction not found")

    if tx.status == "paid":
        sub = db.query(NursePassSubscription).filter(NursePassSubscription.user_id == current_user.id).first()
        return {"status": "success", "message": "Payment already verified", "subscription": sub}

    try:
        await shared_payment_service.verify_payment_signature(
            order_id=req.razorpay_order_id,
            payment_id=req.razorpay_payment_id,
            signature=req.razorpay_signature,
            application_type="NURSEPASS",
        )
    except HTTPException as exc:
        if exc.status_code == 400:
            tx.status = "failed"
            db.commit()
        raise

    tx.payment_id = req.razorpay_payment_id
    tx.signature = req.razorpay_signature
    tx.status = "paid"

    sub = db.query(NursePassSubscription).filter(NursePassSubscription.user_id == current_user.id).first()
    if not sub:
        sub = NursePassSubscription(
            user_id=current_user.id,
            plan_id=tx.plan_id,
            status="active",
            billing_cycle="annual",
            start_date=datetime.utcnow(),
            expiry_date=datetime.utcnow() + timedelta(days=365),
        )
        db.add(sub)
    else:
        sub.plan_id = tx.plan_id
        sub.status = "active"
        sub.start_date = datetime.utcnow()
        sub.expiry_date = datetime.utcnow() + timedelta(days=365)

    inv_num = f"INV-NP-{datetime.utcnow().strftime('%Y')}-{uuid.uuid4().hex[:6].upper()}"
    invoice = NursePassInvoice(
        invoice_number=inv_num,
        user_id=current_user.id,
        transaction_id=tx.order_id,
        amount=tx.amount,
        tax_amount=round(tx.amount * 0.18, 2),
        pdf_url=f"/api/v1/nursepass/payments/invoices/{inv_num}",
    )
    db.add(invoice)
    db.commit()
    db.refresh(sub)

    return {
        "status": "success",
        "message": "Payment verified successfully and subscription activated.",
        "invoice_number": inv_num,
        "subscription_plan": tx.plan_id,
        "subscription": sub,
    }


@router.post("/apply-coupon")
def validate_coupon(req: ApplyCouponRequest, db: Session = Depends(get_db)):
    """Validates coupon code against the target pricing plan."""
    seed_nursepass_data(db)
    code_raw = (req.coupon_code or req.code or "").strip().upper()
    if not code_raw:
        raise HTTPException(status_code=400, detail="Coupon code is required")

    coupon = (
        db.query(NursePassCoupon)
        .filter(
            NursePassCoupon.code == code_raw,
            NursePassCoupon.is_active == True,
        )
        .first()
    )
    if not coupon:
        raise HTTPException(status_code=400, detail="Invalid or expired promo coupon code")

    plan = db.query(NursePassPricingPlan).filter(NursePassPricingPlan.plan_id == req.plan_id).first()
    base_price = plan.monthly_price if plan else 0.0
    if coupon.discount_percent > 0:
        discount_amount = round(base_price * (coupon.discount_percent / 100.0), 2)
    else:
        discount_amount = min(base_price, float(coupon.discount_flat or 0.0))

    return {
        "status": "success",
        "is_valid": True,
        "code": coupon.code,
        "discount_percent": coupon.discount_percent,
        "discount_pct": coupon.discount_percent,
        "discount_amount": discount_amount,
        "final_price": round(max(0.0, base_price - discount_amount), 2),
        "description": coupon.description or f"{int(coupon.discount_percent)}% discount applied",
    }


@router.get("/subscription")
def get_user_subscription(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches user active subscription plan and entitlements."""
    seed_nursepass_data(db)
    sub = db.query(NursePassSubscription).filter(NursePassSubscription.user_id == current_user.id).first()
    if not sub:
        sub = NursePassSubscription(
            user_id=current_user.id,
            plan_id="free",
            status="active",
            billing_cycle="monthly",
            start_date=datetime.utcnow(),
            expiry_date=datetime.utcnow() + timedelta(days=3650),
        )
        db.add(sub)
        db.commit()
        db.refresh(sub)

    plan = db.query(NursePassPricingPlan).filter(NursePassPricingPlan.plan_id == sub.plan_id).first()
    return {
        "status": "success",
        "subscription": sub,
        "plan": plan,
    }


@router.post("/cancel")
def cancel_user_subscription(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Disables auto-renewal and cancels paid subscription at period end."""
    sub = db.query(NursePassSubscription).filter(NursePassSubscription.user_id == current_user.id).first()
    if not sub or sub.plan_id == "free":
        raise HTTPException(status_code=400, detail="No active paid subscription to cancel")

    sub.auto_renew = False
    sub.status = "cancelled"
    db.commit()
    return {"status": "success", "message": "Subscription auto-renewal cancelled."}


@router.get("/history")
def get_payment_history(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches user transaction history and invoices."""
    txs = (
        db.query(NursePassTransaction)
        .filter(NursePassTransaction.user_id == current_user.id)
        .order_by(NursePassTransaction.created_at.desc())
        .all()
    )
    invoices = (
        db.query(NursePassInvoice)
        .filter(NursePassInvoice.user_id == current_user.id)
        .order_by(NursePassInvoice.created_at.desc())
        .all()
    )
    return {
        "status": "success",
        "transactions": txs,
        "invoices": invoices,
    }


@router.get("/invoices/{invoice_number}")
def get_invoice_detail(
    invoice_number: str,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches an invoice owned by the current user."""
    inv = (
        db.query(NursePassInvoice)
        .filter(
            NursePassInvoice.invoice_number == invoice_number,
            NursePassInvoice.user_id == current_user.id,
        )
        .first()
    )
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return {"status": "success", "invoice": inv}


@router.post("/request-refund")
def submit_refund_request(
    req: RequestRefundPayload,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Submits a refund request for a paid transaction owned by the user."""
    tx = (
        db.query(NursePassTransaction)
        .filter(
            NursePassTransaction.order_id == req.transaction_id,
            NursePassTransaction.user_id == current_user.id,
        )
        .first()
    )
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction ID not found")
    if tx.status != "paid":
        raise HTTPException(status_code=400, detail="Only paid transactions are eligible for refund review")

    refund = NursePassRefundRequest(
        user_id=current_user.id,
        transaction_id=req.transaction_id,
        reason=req.reason,
        status="pending",
        refund_amount=tx.amount,
    )
    db.add(refund)
    db.commit()
    db.refresh(refund)

    return {
        "status": "success",
        "success": True,
        "message": "Refund request recorded. Support will review it within 24 hours.",
        "refund_id": refund.id,
    }
