"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, Printer, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function PrintableTaxInvoicePage({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = React.use(params);
  const invoiceId = resolvedParams.id;
  const [inv, setInv] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch(`/api/fmge/payments/invoices/${encodeURIComponent(invoiceId)}`)
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Invoice not found.");
        setInv(data.invoice);
      })
      .catch((err) => setError(err?.message || "Failed to load invoice."))
      .finally(() => setLoading(false));
  }, [invoiceId]);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-8 flex justify-center">
      <div className="max-w-3xl w-full bg-white text-slate-900 rounded-3xl p-8 space-y-6 shadow-2xl">
        {loading ? (
          <div className="text-xs text-slate-500 py-10 text-center">Loading invoice...</div>
        ) : error || !inv ? (
          <div className="space-y-4">
            <div className="p-4 rounded-xl bg-rose-50 text-rose-700 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error || "Invoice unavailable."}</span>
            </div>
            <Link href="/dashboard/subscription" className="text-xs font-bold text-teal-700 hover:underline">
              &larr; Back to Subscription
            </Link>
          </div>
        ) : (
          <>
            <div className="flex justify-between items-start border-b border-slate-200 pb-6">
              <div>
                <h1 className="text-2xl font-black text-slate-900">TAX INVOICE</h1>
                <p className="text-xs text-slate-500 font-mono mt-1">Invoice #: {inv.invoice_id}</p>
                <p className="text-xs text-slate-500">Date: {inv.date}</p>
              </div>
              <div className="text-right">
                <h2 className="font-extrabold text-base text-teal-700">FMGE AI</h2>
                <p className="text-xs text-slate-500">SAC Code: 998431 (Online Education)</p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-6 text-xs bg-slate-50 p-4 rounded-xl border border-slate-200">
              <div>
                <span className="font-bold text-slate-500 uppercase text-[10px]">Billed To:</span>
                <p className="font-bold text-slate-900 mt-0.5">{inv.student_name}</p>
                <p className="text-slate-600">{inv.student_email}</p>
              </div>
              <div>
                <span className="font-bold text-slate-500 uppercase text-[10px]">Payment Details:</span>
                <p className="font-bold text-slate-900 mt-0.5">Order ID: {inv.order_id}</p>
                <p className="text-slate-600">Payment ID: {inv.payment_id || "—"}</p>
                <p className="text-emerald-700 font-bold mt-0.5">Status: {inv.status}</p>
              </div>
            </div>

            <table className="w-full text-xs text-left">
              <thead className="bg-slate-100 text-slate-700 font-bold uppercase text-[10px]">
                <tr>
                  <th className="p-3">Description</th>
                  <th className="p-3 text-right">Base</th>
                  <th className="p-3 text-right">GST (18%)</th>
                  <th className="p-3 text-right">Total</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td className="p-3 font-bold">{inv.plan_name}</td>
                  <td className="p-3 text-right font-mono">₹{Number(inv.base_amount).toFixed(2)}</td>
                  <td className="p-3 text-right font-mono">₹{Number(inv.gst_amount).toFixed(2)}</td>
                  <td className="p-3 text-right font-bold font-mono">₹{Number(inv.total_amount).toFixed(2)}</td>
                </tr>
              </tbody>
            </table>

            <div className="pt-4 border-t border-slate-200 flex justify-between items-center text-xs">
              <Link href="/dashboard/subscription" className="font-bold text-slate-600 hover:text-slate-900 flex items-center gap-1">
                <ArrowLeft className="w-4 h-4" />
                <span>Back to Subscription Dashboard</span>
              </Link>
              <button onClick={() => window.print()} className="px-5 py-2.5 rounded-xl bg-teal-700 text-white font-bold flex items-center gap-1.5">
                <Printer className="w-4 h-4" />
                <span>Print Invoice</span>
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
