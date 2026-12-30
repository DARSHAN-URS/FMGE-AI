"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import Script from "next/script";
import Link from "next/link";
import { CheckCircle2, AlertCircle, ShieldCheck, ArrowLeft, Tag } from "lucide-react";
import { authenticatedFetch, getApiBaseUrl } from "@/lib/api";
import { useAuth } from "@/components/common/AuthContext";

declare global {
  interface Window {
    Razorpay: any;
  }
}

interface PlanItem {
  plan_id: string;
  name: string;
  price_inr: number;
  billing_cycle: string;
  features: string[];
}

function CheckoutContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const { isAuthenticated, user } = useAuth();
  const selectedPlanId = searchParams.get("plan") || "premium";

  const [plans, setPlans] = useState<PlanItem[]>([]);
  const [couponCode, setCouponCode] = useState("");
  const [pricingSummary, setPricingSummary] = useState<{
    base_amount: number;
    discount: number;
    gst_amount: number;
    total_amount: number;
    applied_coupon: string | null;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successInvoice, setSuccessInvoice] = useState<string | null>(null);

  const selectedPlan = plans.find((p) => p.plan_id === selectedPlanId) || null;

  useEffect(() => {
    fetch(`${getApiBaseUrl()}/api/fmge/payments/plans`)
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`HTTP ${res.status}`))))
      .then((data) => {
        const loaded: PlanItem[] = data.plans || [];
        setPlans(loaded);
        const match = loaded.find((p) => p.plan_id === selectedPlanId);
        if (match) {
          const gst = Math.round(match.price_inr * 0.18 * 100) / 100;
          setPricingSummary({
            base_amount: match.price_inr,
            discount: 0,
            gst_amount: gst,
            total_amount: Math.round((match.price_inr + gst) * 100) / 100,
            applied_coupon: null,
          });
        }
      })
      .catch((err) => setError(err?.message || "Failed to load pricing catalog."))
      .finally(() => setLoading(false));
  }, [selectedPlanId]);

  const handleApplyCoupon = async () => {
    if (!couponCode.trim() || !selectedPlan) return;
    setError(null);
    try {
      const res = await fetch(`${getApiBaseUrl()}/api/fmge/payments/apply-coupon`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ plan_id: selectedPlan.plan_id, coupon_code: couponCode.trim() }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Invalid coupon code.");
      setPricingSummary({
        base_amount: data.base_amount,
        discount: data.discount,
        gst_amount: data.gst_amount,
        total_amount: data.total_amount,
        applied_coupon: data.applied_coupon,
      });
    } catch (err: any) {
      setError(err?.message || "Coupon check failed.");
    }
  };

  const handleRazorpayCheckout = async () => {
    if (!isAuthenticated) {
      router.push(`/login?next=${encodeURIComponent(`/checkout?plan=${selectedPlanId}`)}`);
      return;
    }
    if (!selectedPlan) return;
    setProcessing(true);
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/payments/create-order", {
        method: "POST",
        body: JSON.stringify({
          plan_id: selectedPlan.plan_id,
          coupon_code: pricingSummary?.applied_coupon || undefined,
          billing_cycle: "monthly",
        }),
      });
      const orderData = await res.json();
      if (!res.ok) {
        throw new Error(orderData.detail || `Checkout order failed (HTTP ${res.status})`);
      }
      if (typeof window.Razorpay === "undefined") {
        throw new Error("Razorpay Checkout SDK has not finished loading.");
      }

      const rzp = new window.Razorpay({
        key: orderData.key_id,
        amount: orderData.amount_in_subunits,
        currency: orderData.currency,
        name: "FMGE AI",
        description: orderData.plan_name,
        order_id: orderData.order_id,
        prefill: { email: user?.email || "" },
        handler: async (response: any) => {
          const verifyRes = await authenticatedFetch("/api/fmge/payments/verify-payment", {
            method: "POST",
            body: JSON.stringify({
              razorpay_order_id: response.razorpay_order_id,
              razorpay_payment_id: response.razorpay_payment_id,
              razorpay_signature: response.razorpay_signature,
            }),
          });
          const verifyData = await verifyRes.json();
          if (!verifyRes.ok) {
            setError(verifyData.detail || "Payment verification failed.");
          } else {
            setSuccessInvoice(verifyData.invoice_id);
          }
          setProcessing(false);
        },
        modal: {
          ondismiss: () => setProcessing(false),
        },
      });
      rzp.open();
    } catch (err: any) {
      setError(err?.message || "Payment initialization failed.");
      setProcessing(false);
    }
  };

  return (
    <div className="pt-28 pb-20 max-w-3xl mx-auto px-4 sm:px-6 space-y-6">
      <Script src="https://checkout.razorpay.com/v1/checkout.js" strategy="afterInteractive" />

      <Link href="/pricing" className="inline-flex items-center gap-1.5 text-xs font-bold text-teal-600 hover:underline">
        <ArrowLeft className="w-4 h-4" />
        <span>Back to Plans</span>
      </Link>

      {successInvoice ? (
        <div className="p-8 rounded-3xl border border-emerald-500/40 bg-emerald-950/30 text-center space-y-4">
          <CheckCircle2 className="w-12 h-12 text-emerald-400 mx-auto" />
          <h1 className="text-2xl font-extrabold text-white">Subscription Activated!</h1>
          <p className="text-xs text-slate-300">
            Invoice <strong className="text-emerald-400">{successInvoice}</strong> has been generated in your billing history.
          </p>
          <div className="flex justify-center gap-3 pt-2">
            <Link href="/dashboard" className="px-5 py-2.5 rounded-xl bg-teal-600 text-white text-xs font-bold">
              Go to Dashboard
            </Link>
            <Link href={`/invoices/${encodeURIComponent(successInvoice)}`} className="px-5 py-2.5 rounded-xl border border-slate-700 text-xs font-bold text-white">
              View Tax Invoice
            </Link>
          </div>
        </div>
      ) : (
        <div className="p-8 rounded-3xl bg-slate-900 border border-slate-800 text-white space-y-6 shadow-2xl">
          <div className="flex items-center justify-between border-b border-slate-800 pb-4">
            <div>
              <h1 className="text-2xl font-extrabold">FMGE AI Checkout</h1>
              <p className="text-xs text-slate-400">Live Razorpay GST Transaction</p>
            </div>
            <ShieldCheck className="w-6 h-6 text-teal-400" />
          </div>

          {error && (
            <div className="p-3.5 rounded-xl bg-rose-950/70 border border-rose-800 text-rose-200 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {loading ? (
            <div className="text-xs text-slate-400 py-8 text-center">Loading plan details...</div>
          ) : !selectedPlan ? (
            <div className="text-xs text-rose-300">Selected plan &ldquo;{selectedPlanId}&rdquo; was not found.</div>
          ) : (
            <>
              <div className="space-y-2">
                <div className="text-lg font-extrabold text-teal-400">{selectedPlan.name}</div>
                <div className="text-xs text-slate-400">{selectedPlan.billing_cycle}</div>
              </div>

              <div className="flex gap-2">
                <div className="relative flex-1">
                  <Tag className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                  <input
                    type="text"
                    value={couponCode}
                    onChange={(e) => setCouponCode(e.target.value)}
                    placeholder="Coupon code (optional)"
                    className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-700 bg-slate-950 text-xs text-white"
                  />
                </div>
                <button
                  type="button"
                  onClick={handleApplyCoupon}
                  className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-bold"
                >
                  Apply
                </button>
              </div>

              {pricingSummary && (
                <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-2 text-xs">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Base Plan Price</span>
                    <span>₹{pricingSummary.base_amount.toFixed(2)}</span>
                  </div>
                  {pricingSummary.discount > 0 && (
                    <div className="flex justify-between text-emerald-400">
                      <span>Discount ({pricingSummary.applied_coupon})</span>
                      <span>-₹{pricingSummary.discount.toFixed(2)}</span>
                    </div>
                  )}
                  <div className="flex justify-between">
                    <span className="text-slate-400">GST (18%)</span>
                    <span>₹{pricingSummary.gst_amount.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between pt-2 border-t border-slate-800 text-sm font-extrabold">
                    <span>Total Payable</span>
                    <span className="text-teal-400">₹{pricingSummary.total_amount.toFixed(2)}</span>
                  </div>
                </div>
              )}

              <button
                type="button"
                disabled={processing || selectedPlan.price_inr <= 0}
                onClick={handleRazorpayCheckout}
                className="w-full py-3.5 rounded-xl bg-teal-500 hover:bg-teal-400 disabled:opacity-50 text-slate-950 font-extrabold text-xs"
              >
                {processing ? "Opening Razorpay Checkout..." : "Proceed to Secure Razorpay Payment"}
              </button>
            </>
          )}
        </div>
      )}
    </div>
  );
}

export default function CheckoutPage() {
  return (
    <Suspense fallback={<div className="pt-32 text-center text-xs text-slate-400">Loading checkout...</div>}>
      <CheckoutContent />
    </Suspense>
  );
}
