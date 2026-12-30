from datetime import datetime
import logging
import os
import uuid
from typing import Any, Dict, Optional
import razorpay
from fastapi import HTTPException, status

from ..config import settings

logger = logging.getLogger(__name__)


def get_razorpay_credentials():
    rzp_id = (settings.razorpay_key_id or os.getenv("RAZORPAY_KEY_ID") or "").strip()
    rzp_secret = (settings.razorpay_key_secret or os.getenv("RAZORPAY_KEY_SECRET") or "").strip()
    if not rzp_id or not rzp_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Razorpay payment gateway is not configured on the server.",
        )
    return rzp_id, rzp_secret


def get_razorpay_client() -> razorpay.Client:
    rzp_id, rzp_secret = get_razorpay_credentials()
    return razorpay.Client(auth=(rzp_id, rzp_secret))


class SharedPaymentService:
    """Unified Razorpay Payment & Signature Verification Service."""

    async def create_razorpay_order(
        self,
        user_id: str,
        plan_id: str,
        amount: float,
        currency: str = "INR",
        application_type: str = "AURA",
        coupon_code: Optional[str] = None,
    ) -> Dict[str, Any]:
        rzp_id, _ = get_razorpay_credentials()
        client = get_razorpay_client()
        amount_subunits = max(100, int(round(amount * 100)))
        receipt = f"{application_type.lower()}_{uuid.uuid4().hex[:12]}"

        try:
            rzp_order = client.order.create(
                data={
                    "amount": amount_subunits,
                    "currency": currency.upper(),
                    "receipt": receipt,
                    "payment_capture": 1,
                    "notes": {
                        "user_id": user_id,
                        "plan_id": plan_id,
                        "application_type": application_type,
                        "coupon_code": coupon_code or "",
                    },
                }
            )
            return {
                "order_id": rzp_order["id"],
                "user_id": user_id,
                "plan_id": plan_id,
                "amount": amount,
                "currency": currency.upper(),
                "application_type": application_type,
                "status": rzp_order.get("status", "created"),
                "razorpay_key_id": rzp_id,
                "created_at": datetime.utcnow().isoformat(),
            }
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Razorpay order creation error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to initialize Razorpay order: {str(e)}",
            )

    async def verify_payment_signature(
        self,
        order_id: str,
        payment_id: str,
        signature: str,
        application_type: str = "AURA",
    ) -> Dict[str, Any]:
        client = get_razorpay_client()
        try:
            client.utility.verify_payment_signature(
                {
                    "razorpay_order_id": order_id,
                    "razorpay_payment_id": payment_id,
                    "razorpay_signature": signature,
                }
            )
        except Exception as e:
            logger.error(f"Razorpay signature verification failed: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Payment signature verification failed.",
            )

        inv_num = f"INV-{application_type}-2026-{uuid.uuid4().hex[:6].upper()}"
        return {
            "status": "success",
            "order_id": order_id,
            "payment_id": payment_id,
            "invoice_number": inv_num,
            "application_type": application_type,
            "verified_at": datetime.utcnow().isoformat(),
        }


shared_payment_service = SharedPaymentService()
