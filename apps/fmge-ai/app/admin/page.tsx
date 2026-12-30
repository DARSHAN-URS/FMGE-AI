"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ShieldCheck, Cpu, Users, Lock, AlertCircle, ChevronRight } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function SuperAdminCommandCenterPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/admin/overview")
      .then(async (res) => {
        const json = await res.json();
        if (!res.ok) throw new Error(json.detail || `Access denied (HTTP ${res.status})`);
        setData(json);
      })
      .catch((err) => setError(err?.message || "Failed to load admin overview."))
      .finally(() => setLoading(false));
  }, []);

  const suite = data?.suite_metrics;
  const fmgeOps = data?.fmge_operations;

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-7xl">
        <div className="glass-panel p-8 rounded-3xl border border-rose-200 dark:border-slate-800 bg-gradient-to-r from-rose-950 via-slate-900 to-slate-950 text-white flex flex-col md:flex-row items-start md:items-center justify-between gap-6 shadow-2xl">
          <div className="space-y-2">
            <span className="text-xs font-bold text-rose-300 bg-rose-950 px-3 py-1 rounded-full border border-rose-800 inline-flex items-center gap-1">
              <ShieldCheck className="w-3.5 h-3.5 text-rose-400" />
              <span>Super Admin Command Center</span>
            </span>
            <h1 className="text-3xl font-extrabold tracking-tight">
              Platform &amp; AI Operations <span className="text-rose-400">Control Panel</span>
            </h1>
            <p className="text-xs text-slate-300 max-w-xl">
              Live database telemetry across FMGE AI, NursePass, and Aura Routes.
            </p>
          </div>

          <div className="p-5 rounded-2xl bg-white/10 border border-white/15 text-center shrink-0 min-w-[220px]">
            <span className="text-[10px] font-extrabold uppercase tracking-wider text-slate-300">Paid Suite Revenue</span>
            <div className="text-3xl font-black text-emerald-400 mt-1">
              {suite ? `₹${Number(suite.total_suite_revenue_inr || 0).toLocaleString()}` : "—"}
            </div>
            <span className="text-xs font-bold text-teal-300 mt-1 block">
              {suite ? `${suite.total_suite_users} Registered Suite Users` : "Loading..."}
            </span>
          </div>
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading platform metrics...</div>
        ) : data && (
          <>
            <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 text-xs">
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-slate-400 font-bold uppercase text-[10px]">FMGE Students</span>
                <div className="text-2xl font-black text-slate-900 dark:text-white">{fmgeOps?.active_students ?? 0}</div>
              </div>
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-slate-400 font-bold uppercase text-[10px]">QBank Attempts</span>
                <div className="text-2xl font-black text-teal-600">{fmgeOps?.questions_attempted ?? 0}</div>
              </div>
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-slate-400 font-bold uppercase text-[10px]">Completed Mocks</span>
                <div className="text-2xl font-black text-indigo-600">{fmgeOps?.mocks_completed ?? 0}</div>
              </div>
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-slate-400 font-bold uppercase text-[10px]">Paid FMGE Orders</span>
                <div className="text-2xl font-black text-emerald-600">{fmgeOps?.paid_transactions ?? 0}</div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <Link href="/admin/ai" className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-2 hover:border-rose-500">
                <Cpu className="w-5 h-5 text-rose-500" />
                <h3 className="font-bold text-sm">AI Model Configuration</h3>
                <p className="text-xs text-slate-500 flex items-center justify-between">
                  <span>Configure primary/fallback LLM routing</span>
                  <ChevronRight className="w-4 h-4" />
                </p>
              </Link>
              <Link href="/admin/users" className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-2 hover:border-rose-500">
                <Users className="w-5 h-5 text-teal-500" />
                <h3 className="font-bold text-sm">User Directory &amp; Suspensions</h3>
                <p className="text-xs text-slate-500 flex items-center justify-between">
                  <span>Search accounts and manage access</span>
                  <ChevronRight className="w-4 h-4" />
                </p>
              </Link>
              <Link href="/admin/security" className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-2 hover:border-rose-500">
                <Lock className="w-5 h-5 text-amber-500" />
                <h3 className="font-bold text-sm">Feature Flags &amp; Audit Logs</h3>
                <p className="text-xs text-slate-500 flex items-center justify-between">
                  <span>Inspect sessions and toggle flags</span>
                  <ChevronRight className="w-4 h-4" />
                </p>
              </Link>
            </div>
          </>
        )}
      </div>
    </SidebarLayout>
  );
}
