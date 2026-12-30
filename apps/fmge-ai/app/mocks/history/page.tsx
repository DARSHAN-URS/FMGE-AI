"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ChevronRight, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

interface HistoryItem {
  id: string;
  title: string;
  status: string;
  score: number;
  max_marks: number;
  passed: boolean;
  accuracy_pct: number;
  time_taken_seconds: number;
  submitted_at: string | null;
  created_at: string | null;
}

export default function TestHistoryPage() {
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/mock-tests/history")
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`HTTP ${res.status}`))))
      .then((data) => {
        if (data.success && Array.isArray(data.history)) {
          setHistory(data.history);
        }
      })
      .catch((err) => setError(err?.message || "Failed to load attempt history."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-4xl">
        <div>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Past Test Attempt History</h1>
          <p className="text-xs text-slate-500">Review scores and detailed breakdowns from your completed CBT sessions.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading history...</div>
        ) : history.length === 0 ? (
          <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 text-xs text-slate-500">
            No mock test attempts recorded yet.{" "}
            <Link href="/mocks" className="text-teal-600 font-bold hover:underline">
              Start a mock test
            </Link>
            .
          </div>
        ) : (
          <div className="space-y-3">
            {history.map((t) => (
              <div
                key={t.id}
                className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-4"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <h4 className="font-bold text-sm text-slate-900 dark:text-white">{t.title}</h4>
                    <span
                      className={`text-[10px] font-bold px-2 py-0.5 rounded ${t.status !== "completed"
                          ? "bg-amber-100 text-amber-800"
                          : t.passed
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-rose-100 text-rose-800"
                        }`}
                    >
                      {t.status !== "completed" ? "IN PROGRESS" : t.passed ? "PASSED" : "NEEDS REVIEW"}
                    </span>
                  </div>
                  <p className="text-xs text-slate-500">
                    {(t.submitted_at || t.created_at || "").slice(0, 10)} • Accuracy: {t.accuracy_pct}%
                  </p>
                </div>

                <div className="flex items-center gap-4 shrink-0">
                  <span className="font-black text-lg text-teal-600 dark:text-teal-400">
                    {t.score} / {t.max_marks}
                  </span>
                  <Link
                    href={
                      t.status === "completed"
                        ? `/mocks/results/${encodeURIComponent(t.id)}`
                        : `/mocks/simulation?test_id=${encodeURIComponent(t.id)}`
                    }
                    className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white font-bold text-xs shadow flex items-center gap-1"
                  >
                    <span>{t.status === "completed" ? "Report" : "Resume"}</span>
                    <ChevronRight className="w-4 h-4" />
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </SidebarLayout>
  );
}
