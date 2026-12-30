"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, CheckCircle2, AlertCircle } from "lucide-react";
import { submitQuestionAttempt, Question, AttemptResult } from "@/services/fmge_qbank";
import { authenticatedFetch } from "@/lib/api";

export default function ImageQuizPage() {
  const [questions, setQuestions] = useState<Question[]>([]);
  const [idx, setIdx] = useState(0);
  const [selectedOpt, setSelectedOpt] = useState<number | null>(null);
  const [result, setResult] = useState<AttemptResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/questions/list?is_ibq=true&limit=20")
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to load IBQ quiz questions.");
        const list: Question[] = data.questions || [];
        setQuestions(list);
      })
      .catch((err) => setError(err?.message || "Failed to load IBQ quiz questions."))
      .finally(() => setLoading(false));
  }, []);

  const current = questions[idx];

  const handleSubmit = async () => {
    if (!current || selectedOpt === null) return;
    setError(null);
    try {
      const res = await submitQuestionAttempt({
        user_id: "",
        question_id: current.id,
        selected_option: selectedOpt,
        time_taken_seconds: 30,
      });
      setResult(res);
    } catch (err: any) {
      setError(err?.message || "Could not evaluate answer.");
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-4xl">
        <Link href="/images" className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 hover:text-teal-600">
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Image Lab Directory</span>
        </Link>

        <div>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Visual Image Quiz Challenge</h1>
          <p className="text-xs text-slate-500">Live graded IBQ vignettes from the FMGE database.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading || !current ? (
          <div className="text-xs text-slate-500">{loading ? "Loading IBQ questions..." : "No IBQ questions found."}</div>
        ) : (
          <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div className="text-xs font-bold text-teal-600">
              Question {idx + 1} of {questions.length} • {current.subject}
            </div>
            {current.image_url && (
              <div className="rounded-xl overflow-hidden bg-slate-950 max-h-64 flex items-center justify-center p-2">
                <img src={current.image_url} alt={current.topic} className="max-h-60 object-contain rounded" />
              </div>
            )}
            <p className="text-xs font-semibold text-slate-900 dark:text-white">{current.question_stem}</p>

            <div className="space-y-2">
              {current.options.map((opt: any, i: number) => {
                const optIdx = typeof opt === "object" ? opt.id : i;
                const optText = typeof opt === "object" ? opt.text : opt;
                return (
                  <button
                    key={optIdx}
                    disabled={Boolean(result)}
                    onClick={() => setSelectedOpt(optIdx)}
                    className={`w-full text-left p-3 rounded-xl text-xs border ${
                      selectedOpt === optIdx
                        ? "bg-teal-50 border-teal-500 font-bold text-teal-900"
                        : "bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800"
                    }`}
                  >
                    {optText}
                  </button>
                );
              })}
            </div>

            {!result ? (
              <button
                type="button"
                disabled={selectedOpt === null}
                onClick={handleSubmit}
                className="px-5 py-2.5 rounded-xl bg-teal-600 text-white text-xs font-bold disabled:opacity-50"
              >
                Check Answer
              </button>
            ) : (
              <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 text-xs space-y-2">
                <div className={`font-bold flex items-center gap-1.5 ${result.is_correct ? "text-emerald-600" : "text-rose-600"}`}>
                  <CheckCircle2 className="w-4 h-4" />
                  <span>{result.is_correct ? "Correct Answer!" : "Incorrect Answer"}</span>
                </div>
                <p className="text-slate-600 dark:text-slate-300">{result.explanation?.summary}</p>
                {idx < questions.length - 1 && (
                  <button
                    type="button"
                    onClick={() => {
                      setIdx((n) => n + 1);
                      setSelectedOpt(null);
                      setResult(null);
                    }}
                    className="px-4 py-2 rounded-lg bg-teal-600 text-white font-bold"
                  >
                    Next Question &rarr;
                  </button>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </SidebarLayout>
  );
}
