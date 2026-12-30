"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function FacultyAnalyticsPage() {
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/analytics/faculty")
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Faculty analytics require faculty/admin role.");
        setStats(data);
      })
      .catch((err) => setError(err?.message || "Failed to load faculty analytics."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-6xl">
        <div>
          <Link href="/analytics" className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 hover:text-teal-600 mb-2">
            <ArrowLeft className="w-4 h-4" />
            <span>Back to Analytics Dashboard</span>
          </Link>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Faculty &amp; Institution Cohort Dashboard</h1>
          <p className="text-xs text-slate-500">Live cohort statistics queried from PostgreSQL.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading cohort metrics...</div>
        ) : stats && (
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
              <span className="text-[10px] font-bold text-slate-400 uppercase">Enrolled Roster Students</span>
              <div className="text-2xl font-black">{stats.total_roster_students}</div>
            </div>
            <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
              <span className="text-[10px] font-bold text-slate-400 uppercase">Evaluated Mocks</span>
              <div className="text-2xl font-black text-teal-600">{stats.mocks_evaluated}</div>
            </div>
            <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
              <span className="text-[10px] font-bold text-slate-400 uppercase">Cohort Avg Percentage</span>
              <div className="text-2xl font-black text-emerald-600">{stats.cohort_average_pct}%</div>
            </div>
          </div>
        )}
      </div>
    </SidebarLayout>
  );
}
