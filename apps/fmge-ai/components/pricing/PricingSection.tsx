"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Check, ArrowRight, AlertCircle } from "lucide-react";
import { getApiBaseUrl } from "@/lib/api";

interface PricingPlan {
  id: string;
  plan_id?: string;
  name: string;
  price_inr: number;
  billing_cycle: string;
  badge?: string | null;
  features: string[];
  recommended?: boolean;
  cta: string;
}

export function PricingSection() {
  const [plans, setPlans] = useState<PricingPlan[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${getApiBaseUrl()}/api/fmge/pricing`)
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`HTTP ${res.status}`))))
      .then((data) => {
        if (data.success && Array.isArray(data.plans)) {
          setPlans(data.plans);
        } else {
          setError("Unable to load pricing plans from server.");
        }
      })
      .catch((err) => setError(err?.message || "Pricing service unreachable."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <section className="py-20 bg-white dark:bg-slate-900 border-t border-slate-200 dark:border-slate-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-3xl mx-auto space-y-4">
          <span className="text-xs font-bold uppercase tracking-wider text-teal-600 dark:text-teal-400 bg-teal-50 dark:bg-teal-950 px-3 py-1 rounded-full border border-teal-200 dark:border-teal-800">
            Simple Transparent Pricing
          </span>
          <h2 className="text-3xl sm:text-4xl font-extrabold text-slate-900 dark:text-white">
            Invest in Your Medical License with <span className="gradient-text">Clear Terms</span>
          </h2>
          <p className="text-slate-600 dark:text-slate-300 text-base">
            All paid plans use live Razorpay GST billing and activate instantly in your account.
          </p>
        </div>

        {error && (
          <div className="mt-8 p-4 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center justify-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="mt-12 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {loading ? (
            <div className="col-span-full text-center text-xs text-slate-500 py-8">Loading pricing catalog...</div>
          ) : (
            plans.map((plan) => {
              const planKey = plan.plan_id || plan.id;
              return (
                <div
                  key={planKey}
                  className={`rounded-2xl p-6 flex flex-col justify-between transition-all relative ${
                    plan.recommended
                      ? "bg-slate-900 text-white shadow-2xl ring-2 ring-teal-500 transform lg:-translate-y-2"
                      : "bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white"
                  }`}
                >
                  {plan.badge && (
                    <div className="absolute -top-3 left-1/2 -translate-x-1/2 px-3 py-0.5 rounded-full text-[11px] font-extrabold uppercase bg-teal-500 text-slate-950">
                      {plan.badge}
                    </div>
                  )}

                  <div>
                    <h3 className="font-extrabold text-xl">{plan.name}</h3>
                    <p className={`text-xs mt-1 ${plan.recommended ? "text-slate-400" : "text-slate-500 dark:text-slate-400"}`}>
                      {plan.billing_cycle}
                    </p>

                    <div className="my-6">
                      <span className="text-4xl font-black">
                        {plan.price_inr === 0 ? "₹0" : `₹${plan.price_inr.toLocaleString()}`}
                      </span>
                      {plan.price_inr > 0 && <span className="text-xs font-semibold ml-1">/ {plan.billing_cycle}</span>}
                    </div>

                    <ul className="space-y-3 text-xs">
                      {(plan.features || []).map((feat, idx) => (
                        <li key={idx} className="flex items-start gap-2">
                          <Check
                            className={`w-4 h-4 shrink-0 mt-0.5 ${
                              plan.recommended ? "text-teal-400" : "text-teal-600 dark:text-teal-400"
                            }`}
                          />
                          <span className={plan.recommended ? "text-slate-300" : "text-slate-600 dark:text-slate-300"}>
                            {feat}
                          </span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="mt-8">
                    <Link
                      href={plan.price_inr === 0 ? "/register" : `/checkout?plan=${encodeURIComponent(planKey)}`}
                      className={`w-full py-3 rounded-xl font-bold text-xs flex items-center justify-center gap-1.5 transition-all shadow-md ${
                        plan.recommended
                          ? "bg-teal-500 hover:bg-teal-400 text-slate-950 shadow-teal-500/30"
                          : "bg-teal-600 hover:bg-teal-700 text-white"
                      }`}
                    >
                      <span>{plan.cta || "Choose Plan"}</span>
                      <ArrowRight className="w-4 h-4" />
                    </Link>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>
    </section>
  );
}
