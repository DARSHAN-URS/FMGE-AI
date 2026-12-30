"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, AlertTriangle, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function FacultyPortalPage() {
  const [stats, setStats] = useState<any>(null);
  const [students, setStudents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      authenticatedFetch("/api/fmge/analytics/faculty").then((r) => r.json()),
      authenticatedFetch("/api/fmge/institutions/risk-profiles").then((r) => r.json()),
    ])
      .then(([facData, riskData]) => {
        if (!facData?.success) throw new Error(facData?.detail || "Faculty permissions required.");
        setStats(facData);
        setStudents(riskData?.students || []);
      })
      .catch((err) => setError(err?.message || "Failed to load faculty portal."))
      .finally(() => setLoading(false));
  }, []);

  const atRisk = students.filter((s) => s.risk_level !== "On Track");

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-6xl">
        <div>
          <Link href="/institution" className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 hover:text-teal-600 mb-2">
            <ArrowLeft className="w-4 h-4" />
            <span>Back to Institution Dashboard</span>
          </Link>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Faculty Professor Portal</h1>
          <p className="text-xs text-slate-500">Live cohort pass indicators and candidate risk monitoring.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading faculty cohort metrics...</div>
        ) : stats && (
          <>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Cohort Students</span>
                <div className="text-2xl font-black">{stats.total_roster_students}</div>
              </div>
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Mocks Evaluated</span>
                <div className="text-2xl font-black text-teal-600">{stats.mocks_evaluated}</div>
              </div>
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Cohort Average</span>
                <div className="text-2xl font-black text-emerald-600">{stats.cohort_average_pct}%</div>
              </div>
            </div>

            <div className="glass-panel p-6 rounded-2xl border border-rose-200 dark:border-rose-900/60 space-y-4">
              <div className="flex items-center gap-2">
                <AlertTriangle className="w-5 h-5 text-rose-600" />
                <h3 className="font-extrabold text-base">Student Risk Profiles ({atRisk.length} Flagged)</h3>
              </div>
              {atRisk.length === 0 ? (
                <div className="text-xs text-slate-500">No flagged at-risk students in roster.</div>
              ) : (
                <div className="space-y-3">
                  {atRisk.map((st) => (
                    <div key={st.id} className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs">
                      <div>
                        <span className="font-bold">{st.student_name}</span>
                        <span className="text-slate-500 ml-2">{st.email}</span>
                      </div>
                      <span className="font-bold text-rose-600">
                        Est: {st.projected_score_300} / 300 ({st.risk_level})
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </SidebarLayout>
  );
}
