from datetime import datetime, timedelta
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...database import get_db
from ...models_fmge import (
    FMGECoupon,
    FMGEMockSession,
    FMGEPricingPlan,
    FMGEQuestionAttempt,
    FMGERefundRequest,
    FMGESubscription,
    FMGETransaction,
    FMGEUserProfile,
)
from ...payments.payment_service import shared_payment_service
from ...services.email_service import send_email
from .fmge_auth import get_fmge_current_user

fmge_payments_router = APIRouter(prefix="/payments", tags=["FMGE AI Payments & Billing"])


class ApplyCouponRequest(BaseModel):
    plan_id: str
    coupon_code: str


class CreateOrderRequest(BaseModel):
    plan_id: str
    coupon_code: Optional[str] = None
    billing_cycle: str = "monthly"


class VerifyPaymentRequest(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


class RefundRequestPayload(BaseModel):
    payment_id: str
    reason: str


def _calculate_pricing(db: Session, plan: FMGEPricingPlan, coupon_code: Optional[str], billing_cycle: str):
    base = float(plan.price_inr)
    if billing_cycle == "annual" and "Month" in (plan.billing_cycle or ""):
        base = round(base * 10, 2)  # 2 months free on annual billing

    discount = 0.0
    applied_coupon = None
    if coupon_code and coupon_code.strip():
        coupon = (
            db.query(FMGECoupon)
            .filter(FMGECoupon.code == coupon_code.strip().upper(), FMGECoupon.is_active == True)
            .first()
        )
        if not coupon:
            raise HTTPException(status_code=404, detail=f"Coupon '{coupon_code}' is invalid or expired.")
        applied_coupon = coupon.code
        if coupon.discount_percent > 0:
            discount = round(base * (coupon.discount_percent / 100.0), 2)
        elif coupon.discount_flat_inr > 0:
            discount = min(base, float(coupon.discount_flat_inr))

    taxable = max(0.0, round(base - discount, 2))
    gst_amount = round(taxable * 0.18, 2)
    total_amount = round(taxable + gst_amount, 2)
    return {
        "base_amount": base,
        "discount": discount,
        "taxable_amount": taxable,
        "gst_amount": gst_amount,
        "total_amount": total_amount,
        "applied_coupon": applied_coupon,
    }


@fmge_payments_router.get("/plans")
def list_payment_plans(db: Session = Depends(get_db)):
    plans = db.query(FMGEPricingPlan).order_by(FMGEPricingPlan.price_inr.asc()).all()
    coupons = db.query(FMGECoupon).filter(FMGECoupon.is_active == True).all()
    return {
        "success": True,
        "plans": [
            {
                "plan_id": p.plan_id,
                "name": p.name,
                "price_inr": p.price_inr,
                "billing_cycle": p.billing_cycle,
                "badge": p.badge,
                "features": p.features or [],
                "limitations": p.limitations or [],
                "recommended": bool(p.recommended),
                "cta": p.cta,
            }
            for p in plans
        ],
        "active_coupons": [
            {"code": c.code, "description": c.description} for c in coupons
        ],
    }


@fmge_payments_router.post("/apply-coupon")
def apply_coupon(payload: ApplyCouponRequest, db: Session = Depends(get_db)):
    plan = db.query(FMGEPricingPlan).filter(FMGEPricingPlan.plan_id == payload.plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Selected pricing plan not found.")
    calc = _calculate_pricing(db, plan, payload.coupon_code, "monthly")
    return {"success": True, "plan_id": plan.plan_id, **calc}


@fmge_payments_router.post("/create-order")
async def create_razorpay_order(
    payload: CreateOrderRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    plan = db.query(FMGEPricingPlan).filter(FMGEPricingPlan.plan_id == payload.plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Selected pricing plan not found.")
    if plan.price_inr <= 0:
        raise HTTPException(status_code=400, detail="Free tier does not require payment checkout.")

    calc = _calculate_pricing(db, plan, payload.coupon_code, payload.billing_cycle)
    if calc["total_amount"] <= 0:
        raise HTTPException(status_code=400, detail="Payable amount must be greater than zero.")

    order = await shared_payment_service.create_razorpay_order(
        user_id=current_user.id,
        plan_id=plan.plan_id,
        amount=calc["total_amount"],
        currency="INR",
        application_type="FMGE",
        coupon_code=calc["applied_coupon"],
    )

    tx = FMGETransaction(
        order_id=order["order_id"],
        user_id=current_user.id,
        plan_id=plan.plan_id,
        base_amount=calc["base_amount"],
        discount=calc["discount"],
        gst_amount=calc["gst_amount"],
        total_amount=calc["total_amount"],
        currency=order["currency"],
        status="created",
    )
    db.add(tx)
    db.commit()

    return {
        "success": True,
        "key_id": order["razorpay_key_id"],
        "order_id": order["order_id"],
        "amount": order["amount"],
        "amount_in_subunits": max(100, int(round(calc["total_amount"] * 100))),
        "currency": order["currency"],
        "plan_id": plan.plan_id,
        "plan_name": plan.name,
        **calc,
    }


@fmge_payments_router.post("/verify-payment")
async def verify_razorpay_payment(
    payload: VerifyPaymentRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    tx = (
        db.query(FMGETransaction)
        .filter(
            FMGETransaction.order_id == payload.razorpay_order_id,
            FMGETransaction.user_id == current_user.id,
        )
        .first()
    )
    if not tx:
        raise HTTPException(status_code=404, detail="Payment order not found for this user.")

    try:
        await shared_payment_service.verify_payment_signature(
            order_id=payload.razorpay_order_id,
            payment_id=payload.razorpay_payment_id,
            signature=payload.razorpay_signature,
            application_type="FMGE",
        )
    except HTTPException as exc:
        if exc.status_code == 400:
            tx.status = "failed"
            db.commit()
        raise

    invoice_id = f"INV-FMGE-{datetime.utcnow().strftime('%Y%m')}-{tx.id:04d}"
    tx.payment_id = payload.razorpay_payment_id
    tx.signature = payload.razorpay_signature
    tx.invoice_id = invoice_id
    tx.status = "PAID"

    plan = db.query(FMGEPricingPlan).filter(FMGEPricingPlan.plan_id == tx.plan_id).first()
    duration_days = 180 if "6-Month" in (plan.billing_cycle if plan else "") else 30

    sub = db.query(FMGESubscription).filter(FMGESubscription.user_id == current_user.id).first()
    now = datetime.utcnow()
    if not sub:
        sub = FMGESubscription(
            user_id=current_user.id,
            plan_id=tx.plan_id,
            status="ACTIVE",
            billing_cycle=plan.billing_cycle if plan else "monthly",
            start_date=now,
            expires_at=now + timedelta(days=duration_days),
        )
        db.add(sub)
    else:
        sub.plan_id = tx.plan_id
        sub.status = "ACTIVE"
        sub.billing_cycle = plan.billing_cycle if plan else "monthly"
        sub.start_date = now
        sub.expires_at = now + timedelta(days=duration_days)

    db.commit()

    try:
        send_email(
            to_email=current_user.email,
            subject=f"FMGE AI Payment Receipt — {invoice_id}",
            body_html=(
                f"<p>Hi {current_user.full_name},</p>"
                f"<p>Thank you for upgrading to <strong>{plan.name if plan else tx.plan_id}</strong>. "
                f"Total Paid: INR {tx.total_amount:.2f} (Incl. 18% GST). Invoice ID: <strong>{invoice_id}</strong>.</p>"
            ),
        )
    except Exception:
        pass

    return {
        "success": True,
        "status": "PAID",
        "invoice_id": invoice_id,
        "plan_id": tx.plan_id,
        "expires_at": sub.expires_at.isoformat() if sub.expires_at else None,
    }


@fmge_payments_router.get("/subscription-status")
def get_subscription_status(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    sub = db.query(FMGESubscription).filter(FMGESubscription.user_id == current_user.id).first()
    plan_id = sub.plan_id if sub else "free"
    plan = db.query(FMGEPricingPlan).filter(FMGEPricingPlan.plan_id == plan_id).first()
    qbank_used = db.query(FMGEQuestionAttempt).filter(FMGEQuestionAttempt.user_id == current_user.id).count()
    mocks_used = db.query(FMGEMockSession).filter(FMGEMockSession.user_id == current_user.id).count()

    return {
        "success": True,
        "subscription": {
            "plan_id": plan_id,
            "plan_name": plan.name if plan else "Free Foundation Plan",
            "price_inr": plan.price_inr if plan else 0.0,
            "status": sub.status if sub else "ACTIVE",
            "billing_cycle": sub.billing_cycle if sub else "free",
            "auto_renew": bool(sub.auto_renew) if sub else False,
            "expires_at": sub.expires_at.isoformat() if sub and sub.expires_at else None,
        },
        "usage": {
            "qbank_attempts": qbank_used,
            "mocks_taken": mocks_used,
        },
    }


@fmge_payments_router.get("/invoices")
def list_invoices(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    txs = (
        db.query(FMGETransaction)
        .filter(FMGETransaction.user_id == current_user.id, FMGETransaction.status == "PAID")
        .order_by(FMGETransaction.created_at.desc())
        .all()
    )
    return {
        "success": True,
        "invoices": [
            {
                "invoice_id": t.invoice_id or t.order_id,
                "order_id": t.order_id,
                "payment_id": t.payment_id,
                "plan_id": t.plan_id,
                "base_amount": t.base_amount,
                "discount": t.discount,
                "gst_amount": t.gst_amount,
                "total_amount": t.total_amount,
                "currency": t.currency,
                "status": t.status,
                "date": t.created_at.strftime("%Y-%m-%d") if t.created_at else "",
            }
            for t in txs
        ],
    }


@fmge_payments_router.get("/invoices/{invoice_id}")
def get_invoice_detail(
    invoice_id: str,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    tx = (
        db.query(FMGETransaction)
        .filter(
            FMGETransaction.user_id == current_user.id,
            (FMGETransaction.invoice_id == invoice_id) | (FMGETransaction.order_id == invoice_id),
        )
        .first()
    )
    if not tx:
        raise HTTPException(status_code=404, detail="Invoice not found.")
    plan = db.query(FMGEPricingPlan).filter(FMGEPricingPlan.plan_id == tx.plan_id).first()
    return {
        "success": True,
        "invoice": {
            "invoice_id": tx.invoice_id or tx.order_id,
            "order_id": tx.order_id,
            "payment_id": tx.payment_id,
            "student_name": current_user.full_name,
            "student_email": current_user.email,
            "plan_name": plan.name if plan else tx.plan_id,
            "base_amount": tx.base_amount,
            "discount": tx.discount,
            "gst_amount": tx.gst_amount,
            "total_amount": tx.total_amount,
            "currency": tx.currency,
            "status": tx.status,
            "date": tx.created_at.strftime("%Y-%m-%d") if tx.created_at else "",
        },
    }


@fmge_payments_router.post("/request-refund")
def request_refund(
    payload: RefundRequestPayload,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    tx = (
        db.query(FMGETransaction)
        .filter(
            FMGETransaction.user_id == current_user.id,
            FMGETransaction.payment_id == payload.payment_id,
        )
        .first()
    )
    if not tx:
        raise HTTPException(status_code=404, detail="Matching paid transaction not found.")
    req = FMGERefundRequest(
        id=f"REF-{uuid.uuid4().hex[:8].upper()}",
        user_id=current_user.id,
        payment_id=payload.payment_id,
        reason=payload.reason.strip(),
        status="PENDING_REVIEW",
    )
    db.add(req)
    db.commit()
    return {
        "success": True,
        "refund_id": req.id,
        "status": req.status,
        "message": "Refund request recorded for finance team review.",
    }
