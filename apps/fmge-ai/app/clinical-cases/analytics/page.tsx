"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function ClinicalAnalyticsPage() {
  const [data, setData] = useState<{
    total_completed: number;
    average_score_pct: number;
    sessions: Array<{
      id: string;
      case_id: string;
      submitted_diagnosis: string;
      score: number;
      completed_at: string | null;
    }>;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/clinical-cases/analytics")
      .then(async (res) => {
        const json = await res.json();
        if (!res.ok) throw new Error(json.detail || "Failed to load clinical analytics.");
        setData(json);
      })
      .catch((err) => setError(err?.message || "Failed to load analytics."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-4xl">
        <div>
          <Link
            href="/clinical-cases"
            className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 dark:text-slate-300 hover:text-teal-600 mb-2"
          >
            <ArrowLeft className="w-4 h-4" />
            <span>Back to Clinical Hub</span>
          </Link>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Clinical Reasoning Analytics</h1>
          <p className="text-xs text-slate-500">Metrics across your completed virtual patient encounters.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading || !data ? (
          <div className="text-xs text-slate-500">Loading analytics...</div>
        ) : (
          <>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Cases Completed</span>
                <div className="text-2xl font-black text-teal-600">{data.total_completed}</div>
              </div>
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Average Evaluation Score</span>
                <div className="text-2xl font-black text-emerald-600">{data.average_score_pct}%</div>
              </div>
            </div>

            <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-3">
              <h3 className="font-extrabold text-base text-slate-900 dark:text-white">Completed Case Log</h3>
              {data.sessions.length === 0 ? (
                <div className="text-xs text-slate-500">No evaluated clinical cases yet.</div>
              ) : (
                <div className="space-y-2">
                  {data.sessions.map((s) => (
                    <div
                      key={s.id}
                      className="p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs"
                    >
                      <div>
                        <span className="font-bold">Case {s.case_id}</span>
                        <span className="text-slate-500 ml-2">Diagnosis: {s.submitted_diagnosis || "N/A"}</span>
                      </div>
                      <span className="font-black text-teal-600">{s.score}%</span>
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
