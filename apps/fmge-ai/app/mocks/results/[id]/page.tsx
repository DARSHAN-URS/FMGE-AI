"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { CheckCircle2, AlertCircle, ArrowLeft } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function MockTestResultsPage() {
  const params = useParams<{ id: string }>();
  const testId = params?.id || "";
  const [activeTab, setActiveTab] = useState<"analytics" | "review">("analytics");
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!testId) return;
    authenticatedFetch(`/api/fmge/mock-tests/${encodeURIComponent(testId)}/result`)
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || `Failed to load report (HTTP ${res.status})`);
        setResult(data);
      })
      .catch((err) => setError(err?.message || "Could not load mock test report."))
      .finally(() => setLoading(false));
  }, [testId]);

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-6xl">
        <Link href="/mocks/history" className="inline-flex items-center gap-1.5 text-xs font-bold text-teal-600 hover:underline">
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Mock History</span>
        </Link>

        {error && (
          <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading || !result ? (
          <div className="text-xs text-slate-500">{loading ? "Evaluating mock report..." : "Report unavailable."}</div>
        ) : (
          <>
            <div className="glass-panel p-8 rounded-3xl border border-teal-200 dark:border-slate-800 bg-gradient-to-r from-teal-900 via-slate-900 to-slate-950 text-white flex flex-col md:flex-row items-start md:items-center justify-between gap-6 shadow-2xl">
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <span
                    className={`text-xs font-bold px-3 py-1 rounded-full border flex items-center gap-1 ${
                      result.passed
                        ? "text-emerald-300 bg-emerald-950 border-emerald-800"
                        : "text-rose-300 bg-rose-950 border-rose-800"
                    }`}
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    <span>
                      {result.result} (Cutoff: {result.pass_cutoff}/{result.max_marks})
                    </span>
                  </span>
                  <span className="text-xs font-bold text-teal-300 bg-teal-950 px-3 py-1 rounded-full border border-teal-800">
                    {result.percentile}th Percentile
                  </span>
                </div>
                <h1 className="text-3xl font-extrabold tracking-tight">{result.title}</h1>
                <p className="text-xs text-slate-300">
                  Correct: {result.correct_count} • Incorrect: {result.incorrect_count} • Unattempted: {result.unattempted_count}
                </p>
              </div>

              <div className="p-5 rounded-2xl bg-white/10 backdrop-blur-md border border-white/15 text-center shrink-0 min-w-[180px]">
                <div className="text-3xl font-black text-teal-300">
                  {result.total_score} / {result.max_marks}
                </div>
                <div className="text-[10px] font-extrabold uppercase tracking-wider text-slate-300 mt-1">
                  Avg Pace: {result.speed_per_question_seconds}s / MCQ
                </div>
              </div>
            </div>

            <div className="flex gap-2 border-b border-slate-200 dark:border-slate-800 pb-3">
              <button
                onClick={() => setActiveTab("analytics")}
                className={`px-4 py-2 rounded-xl text-xs font-bold ${
                  activeTab === "analytics" ? "bg-teal-600 text-white" : "bg-white dark:bg-slate-900 border border-slate-200"
                }`}
              >
                Subject Breakdown
              </button>
              <button
                onClick={() => setActiveTab("review")}
                className={`px-4 py-2 rounded-xl text-xs font-bold ${
                  activeTab === "review" ? "bg-teal-600 text-white" : "bg-white dark:bg-slate-900 border border-slate-200"
                }`}
              >
                Question Review ({(result.review_questions || []).length})
              </button>
            </div>

            {activeTab === "analytics" && (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {Object.entries(result.subject_breakdown || {}).map(([subj, stats]: [string, any]) => (
                  <div key={subj} className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-2 text-xs">
                    <div className="flex justify-between font-bold">
                      <span>{subj}</span>
                      <span className="text-teal-600">{stats.accuracy_pct}%</span>
                    </div>
                    <div className="text-slate-500">
                      {stats.correct} / {stats.total} correct
                    </div>
                  </div>
                ))}
              </div>
            )}

            {activeTab === "review" && (
              <div className="space-y-4">
                {(result.review_questions || []).map((q: any, idx: number) => (
                  <div key={q.id} className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-2 text-xs">
                    <div className="flex justify-between font-bold">
                      <span className="text-teal-600">
                        Q{idx + 1} • {q.subject}
                      </span>
                      <span className={q.is_correct ? "text-emerald-600" : "text-rose-600"}>
                        {q.selected_option === null || q.selected_option === undefined
                          ? "Unattempted"
                          : q.is_correct
                          ? "Correct"
                          : "Incorrect"}
                      </span>
                    </div>
                    <p className="font-semibold text-slate-900 dark:text-white">{q.question_stem}</p>
                    <div className="text-slate-600 dark:text-slate-300">
                      Correct Answer:{" "}
                      <strong>
                        {typeof q.options?.[q.correct_option] === "object"
                          ? q.options?.[q.correct_option]?.text
                          : q.options?.[q.correct_option]}
                      </strong>
                    </div>
                    {q.explanation?.summary && <p className="text-slate-500">{q.explanation.summary}</p>}
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </SidebarLayout>
  );
}
