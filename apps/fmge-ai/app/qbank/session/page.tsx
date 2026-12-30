"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { Clock, ArrowLeft, Bookmark, Sparkles, Maximize2, AlertCircle } from "lucide-react";
import { submitQuestionAttempt, toggleQuestionBookmark, Question, AttemptResult } from "@/services/fmge_qbank";
import { authenticatedFetch } from "@/lib/api";
import { ImageZoomModal } from "@/components/qbank/ImageZoomModal";

function QBankSessionContent() {
  const searchParams = useSearchParams();
  const subject = searchParams.get("subject") || undefined;
  const mode = searchParams.get("mode") || undefined;
  const count = Number(searchParams.get("count") || 25);

  const [questions, setQuestions] = useState<Question[]>([]);
  const [idx, setIdx] = useState(0);
  const [selectedOpt, setSelectedOpt] = useState<number | null>(null);
  const [attemptResult, setAttemptResult] = useState<AttemptResult | null>(null);
  const [bookmarked, setBookmarked] = useState(false);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [showImageZoom, setShowImageZoom] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const qs = new URLSearchParams();
    if (subject) qs.set("subject", subject);
    if (mode === "ibq") qs.set("is_ibq", "true");
    qs.set("limit", String(count));
    authenticatedFetch(`/api/fmge/questions/list?${qs.toString()}`)
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to load questions from database.");
        setQuestions(data.questions || []);
      })
      .catch((err) => setError(err?.message || "Failed to load questions from database."))
      .finally(() => setLoading(false));
  }, [subject, mode, count]);

  useEffect(() => {
    if (attemptResult || !questions.length) return;
    const timer = setInterval(() => setElapsedSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, [attemptResult, questions.length, idx]);

  const currentQ: any = questions[idx];

  const handleSubmitAnswer = async () => {
    if (!currentQ || selectedOpt === null) return;
    setError(null);
    try {
      const res = await submitQuestionAttempt({
        user_id: "",
        question_id: currentQ.id,
        selected_option: selectedOpt,
        time_taken_seconds: elapsedSeconds,
      });
      setAttemptResult(res);
    } catch (err: any) {
      setError(err?.message || "Failed to evaluate question attempt.");
    }
  };

  const handleBookmarkToggle = async () => {
    if (!currentQ) return;
    setError(null);
    try {
      const res = await toggleQuestionBookmark("", currentQ.id);
      setBookmarked(res.is_bookmarked);
    } catch (err: any) {
      setError(err?.message || "Bookmark failed.");
    }
  };

  const handleNext = () => {
    if (idx < questions.length - 1) {
      setIdx((n) => n + 1);
      setSelectedOpt(null);
      setAttemptResult(null);
      setElapsedSeconds(0);
      setBookmarked(Boolean((questions[idx + 1] as any)?.is_bookmarked));
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-6 max-w-6xl">
        <div className="glass-panel p-4 rounded-2xl border border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <Link href="/qbank" className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 hover:text-teal-600">
            <ArrowLeft className="w-4 h-4" />
            <span>Exit Session</span>
          </Link>
          <div className="flex items-center gap-4">
            <span className="text-xs font-bold text-slate-500">
              {questions.length ? `Question ${idx + 1} of ${questions.length}` : "No Questions"}
            </span>
            <div className="flex items-center gap-1 text-xs font-mono font-bold text-teal-600 bg-teal-50 px-2.5 py-1 rounded">
              <Clock className="w-3.5 h-3.5" />
              <span>{elapsedSeconds}s</span>
            </div>
          </div>
          <button
            type="button"
            disabled={!currentQ}
            onClick={handleBookmarkToggle}
            className="p-2 rounded-xl border border-slate-200 text-xs font-bold flex items-center gap-1"
          >
            <Bookmark className={`w-3.5 h-3.5 ${bookmarked || currentQ?.is_bookmarked ? "fill-teal-600 text-teal-600" : ""}`} />
            <span>Bookmark</span>
          </button>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading || !currentQ ? (
          <div className="text-xs text-slate-500">
            {loading ? "Loading clinical vignettes..." : "No questions match the selected filter."}
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className={`${attemptResult ? "lg:col-span-6" : "lg:col-span-12"} glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-5`}>
              <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded-full text-[10px] font-extrabold bg-teal-100 text-teal-800">
                    {currentQ.subject}
                  </span>
                  <span className="text-xs text-slate-500">{currentQ.topic}</span>
                </div>
                <span className="text-[10px] font-bold text-amber-600 bg-amber-50 px-2 py-0.5 rounded">
                  {currentQ.difficulty}
                </span>
              </div>

              {currentQ.is_ibq && currentQ.image_url && (
                <div className="relative rounded-xl overflow-hidden border border-slate-200 bg-slate-950">
                  <img src={currentQ.image_url} alt={currentQ.topic} className="w-full h-56 object-cover" />
                  <button
                    type="button"
                    onClick={() => setShowImageZoom(true)}
                    className="absolute top-2 right-2 p-1.5 rounded-lg bg-black/60 text-white text-xs flex items-center gap-1"
                  >
                    <Maximize2 className="w-3.5 h-3.5" />
                    <span>Zoom</span>
                  </button>
                </div>
              )}

              <p className="text-sm font-medium leading-relaxed">{currentQ.question_stem}</p>

              <div className="space-y-2.5">
                {(currentQ.options || []).map((opt: any, optIdx: number) => {
                  const optId = typeof opt === "object" ? opt.id : optIdx;
                  const optText = typeof opt === "object" ? opt.text : opt;
                  const chosen = selectedOpt === optId;
                  const isCorrectOpt = attemptResult?.correct_option === optId;
                  return (
                    <button
                      key={optId}
                      type="button"
                      disabled={Boolean(attemptResult)}
                      onClick={() => setSelectedOpt(optId)}
                      className={`w-full text-left p-3.5 rounded-xl border text-xs font-semibold flex items-center gap-3 ${
                        attemptResult
                          ? isCorrectOpt
                            ? "border-emerald-500 bg-emerald-50 text-emerald-900 font-bold"
                            : chosen
                            ? "border-rose-500 bg-rose-50 text-rose-900"
                            : "border-slate-200 dark:border-slate-800"
                          : chosen
                          ? "border-teal-600 bg-teal-50/60 ring-2 ring-teal-500"
                          : "border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900"
                      }`}
                    >
                      <span className="w-6 h-6 rounded-full border border-slate-300 flex items-center justify-center font-bold">
                        {String.fromCharCode(65 + optIdx)}
                      </span>
                      <span>{optText}</span>
                    </button>
                  );
                })}
              </div>

              {!attemptResult && (
                <button
                  type="button"
                  disabled={selectedOpt === null}
                  onClick={handleSubmitAnswer}
                  className="px-6 py-3 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white font-bold text-xs"
                >
                  Submit Answer &amp; View Rationale
                </button>
              )}
            </div>

            {attemptResult && (
              <div className="lg:col-span-6 glass-panel p-6 rounded-2xl border border-teal-200 dark:border-slate-800 space-y-4 text-xs">
                <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
                  <span className="font-extrabold text-sm flex items-center gap-2">
                    <Sparkles className="w-4 h-4 text-teal-600" />
                    <span>Clinical Rationale</span>
                  </span>
                  <span className={`font-bold px-2.5 py-1 rounded ${attemptResult.is_correct ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-800"}`}>
                    {attemptResult.is_correct ? "Correct" : "Incorrect"}
                  </span>
                </div>

                {attemptResult.explanation?.correct_rationale && (
                  <p className="leading-relaxed">{attemptResult.explanation.correct_rationale}</p>
                )}

                {attemptResult.explanation?.high_yield_pearl && (
                  <div className="p-3 rounded-xl bg-teal-50 dark:bg-teal-950/60 border border-teal-200 text-teal-900 dark:text-teal-200">
                    <strong>High-Yield Pearl:</strong> {attemptResult.explanation.high_yield_pearl}
                  </div>
                )}

                {idx < questions.length - 1 ? (
                  <button type="button" onClick={handleNext} className="px-6 py-2.5 rounded-xl bg-teal-600 text-white font-bold">
                    Next Question &rarr;
                  </button>
                ) : (
                  <Link href="/analytics" className="inline-block px-6 py-2.5 rounded-xl bg-slate-900 text-white font-bold">
                    Finish &amp; View Analytics
                  </Link>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {showImageZoom && currentQ?.image_url && (
        <ImageZoomModal imageUrl={currentQ.image_url} title={currentQ.topic} onClose={() => setShowImageZoom(false)} />
      )}
    </SidebarLayout>
  );
}

export default function QBankSessionPage() {
  return (
    <Suspense fallback={<div className="p-8 text-xs text-slate-500">Loading QBank Session...</div>}>
      <QBankSessionContent />
    </Suspense>
  );
}
