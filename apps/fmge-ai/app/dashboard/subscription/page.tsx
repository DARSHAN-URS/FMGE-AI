"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { CheckCircle2, Download, ArrowUpRight, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function SubscriptionManagerPage() {
  const [sub, setSub] = useState<any>(null);
  const [usage, setUsage] = useState<any>(null);
  const [invoices, setInvoices] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      authenticatedFetch("/api/fmge/payments/subscription-status").then((r) => r.json()),
      authenticatedFetch("/api/fmge/payments/invoices").then((r) => r.json()),
    ])
      .then(([subData, invData]) => {
        if (subData?.success) {
          setSub(subData.subscription);
          setUsage(subData.usage);
        }
        if (invData?.success) {
          setInvoices(invData.invoices || []);
        }
      })
      .catch((err) => setError(err?.message || "Failed to load subscription billing details."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-5xl">
        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading || !sub ? (
          <div className="text-xs text-slate-500">Loading subscription &amp; billing...</div>
        ) : (
          <>
            <div className="glass-panel p-8 rounded-3xl border border-teal-200 dark:border-slate-800 bg-slate-900 text-white flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
              <div className="space-y-2">
                <span className="text-xs font-bold text-teal-300 bg-teal-950 px-3 py-1 rounded-full border border-teal-800 inline-flex items-center gap-1">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>{sub.status}</span>
                </span>
                <h1 className="text-3xl font-extrabold">{sub.plan_name}</h1>
                <p className="text-xs text-slate-300">
                  {sub.expires_at ? `Valid until ${sub.expires_at.slice(0, 10)}` : "Free Tier Access"}
                </p>
              </div>
              <Link
                href="/pricing"
                className="px-6 py-3 rounded-xl bg-teal-500 hover:bg-teal-400 text-slate-950 font-bold text-xs flex items-center gap-1.5"
              >
                <span>Change / Upgrade Plan</span>
                <ArrowUpRight className="w-4 h-4" />
              </Link>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-slate-400 font-bold uppercase text-[10px]">QBank Attempts Logged</span>
                <div className="text-2xl font-black text-teal-600">{usage?.qbank_attempts ?? 0}</div>
              </div>
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-slate-400 font-bold uppercase text-[10px]">Mock Tests Taken</span>
                <div className="text-2xl font-black text-teal-600">{usage?.mocks_taken ?? 0}</div>
              </div>
            </div>

            <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
              <h3 className="font-extrabold text-base">Billing History &amp; Tax Invoices</h3>
              {invoices.length === 0 ? (
                <div className="text-xs text-slate-500">No paid GST invoices yet.</div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-100 dark:bg-slate-900 text-slate-500 font-bold uppercase text-[10px]">
                      <tr>
                        <th className="p-3">Invoice ID</th>
                        <th className="p-3">Plan</th>
                        <th className="p-3">Amount (Incl GST)</th>
                        <th className="p-3">Date</th>
                        <th className="p-3 text-right">View</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {invoices.map((inv) => (
                        <tr key={inv.invoice_id}>
                          <td className="p-3 font-mono font-bold">{inv.invoice_id}</td>
                          <td className="p-3 font-bold">{inv.plan_id}</td>
                          <td className="p-3 font-bold">₹{Number(inv.total_amount).toFixed(2)}</td>
                          <td className="p-3 text-slate-500">{inv.date}</td>
                          <td className="p-3 text-right">
                            <Link href={`/invoices/${encodeURIComponent(inv.invoice_id)}`} className="inline-flex items-center gap-1 font-bold text-teal-600 hover:underline">
                              <Download className="w-3.5 h-3.5" />
                              <span>Tax Invoice</span>
                            </Link>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </SidebarLayout>
  );
}
