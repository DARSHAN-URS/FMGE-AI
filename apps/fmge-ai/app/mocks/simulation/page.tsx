"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Clock, Save, ChevronLeft, ChevronRight, Bookmark, AlertTriangle, AlertCircle } from "lucide-react";
import { autoSaveMockAnswers, submitMockTest } from "@/services/fmge_mocks";
import { authenticatedFetch } from "@/lib/api";

function MockSimulationContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const testId = searchParams.get("test_id") || "gt-01";

  const [sessionId, setSessionId] = useState<string>(testId);
  const [title, setTitle] = useState("NBE FMGE Examination Simulator");
  const [questions, setQuestions] = useState<any[]>([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [markedForReview, setMarkedForReview] = useState<Record<number, boolean>>({});
  const [timeRemaining, setTimeRemaining] = useState<number>(1800);
  const [initialDuration, setInitialDuration] = useState<number>(1800);
  const [autoSaveStatus, setAutoSaveStatus] = useState("Saved");
  const [showSubmitModal, setShowSubmitModal] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch(`/api/fmge/mock-tests/${encodeURIComponent(testId)}/questions`)
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || `Failed to load mock exam (HTTP ${res.status})`);
        setSessionId(data.session_id || testId);
        setTitle(data.title || "NBE FMGE CBT Simulator");
        setQuestions(data.questions || []);
        const secs = Number(data.time_remaining_seconds || 1800);
        setTimeRemaining(secs);
        setInitialDuration(secs);
        if (data.saved_answers) {
          const parsed: Record<number, number> = {};
          Object.entries(data.saved_answers).forEach(([k, v]) => {
            parsed[Number(k)] = Number(v);
          });
          setAnswers(parsed);
        }
      })
      .catch((err) => setError(err?.message || "Could not initialize mock session."))
      .finally(() => setLoading(false));
  }, [testId]);

  useEffect(() => {
    if (loading || !questions.length) return;
    const t = setInterval(() => {
      setTimeRemaining((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(t);
  }, [loading, questions.length]);

  const formatTimer = (totalSec: number) => {
    const h = Math.floor(totalSec / 3600);
    const m = Math.floor((totalSec % 3600) / 60);
    const s = totalSec % 60;
    return [h, m, s].map((v) => String(v).padStart(2, "0")).join(":");
  };

  const currentQ = questions[currentIndex];

  const handleSelectOption = async (optId: number) => {
    if (!currentQ) return;
    const nextAnswers = { ...answers, [currentQ.id]: optId };
    setAnswers(nextAnswers);
    setAutoSaveStatus("Saving...");
    try {
      const strAnswers = Object.fromEntries(Object.entries(nextAnswers).map(([k, v]) => [String(k), v]));
      await autoSaveMockAnswers({
        user_id: "",
        test_id: sessionId,
        answers: strAnswers,
        time_remaining_seconds: timeRemaining,
      });
      setAutoSaveStatus("Synced to DB");
    } catch {
      setAutoSaveStatus("Sync pending");
    }
  };

  const handleFinalSubmit = async () => {
    setSubmitting(true);
    setError(null);
    try {
      const strAnswers = Object.fromEntries(Object.entries(answers).map(([k, v]) => [String(k), v]));
      const res: any = await submitMockTest({
        user_id: "",
        test_id: sessionId,
        answers: strAnswers,
        time_taken_seconds: Math.max(1, initialDuration - timeRemaining),
      });
      router.push(`/mocks/results/${encodeURIComponent(res.session_id || sessionId)}`);
    } catch (err: any) {
      setError(err?.message || "Mock submission failed.");
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="bg-slate-900 border-b border-slate-800 px-6 py-3 flex items-center justify-between sticky top-0 z-40">
        <div>
          <h1 className="font-extrabold text-sm text-white">{title}</h1>
          <p className="text-[10px] text-slate-400">Live Timed NBE CBT Workspace</p>
        </div>

        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-teal-950 border border-teal-800 text-teal-300 text-xs font-mono font-bold">
            <Clock className="w-4 h-4 text-teal-400" />
            <span>{formatTimer(timeRemaining)}</span>
          </div>

          <button
            type="button"
            disabled={!questions.length}
            onClick={() => setShowSubmitModal(true)}
            className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 disabled:opacity-50 text-white font-bold text-xs"
          >
            Finish &amp; Submit Exam
          </button>
        </div>
      </header>

      {error && (
        <div className="m-6 p-4 rounded-xl bg-rose-950/70 border border-rose-800 text-rose-200 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading || !currentQ ? (
        <div className="p-8 text-xs text-slate-400">
          {loading ? "Loading mock session questions..." : "No questions found in this mock test."}
        </div>
      ) : (
        <div className="flex-1 grid grid-cols-1 lg:grid-cols-12">
          <main className="lg:col-span-8 p-6 sm:p-8 space-y-6 flex flex-col justify-between border-r border-slate-800">
            <div className="space-y-6">
              <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                <span className="text-xs font-bold text-teal-400 bg-teal-950 px-3 py-1 rounded border border-teal-800">
                  Question {currentIndex + 1} of {questions.length} • {currentQ.subject}
                </span>
                <span className="text-[11px] text-slate-400 flex items-center gap-1 font-mono">
                  <Save className="w-3.5 h-3.5 text-emerald-400" />
                  <span>{autoSaveStatus}</span>
                </span>
              </div>

              <p className="text-base font-semibold text-slate-100 leading-relaxed">
                {currentQ.question_stem || currentQ.stem}
              </p>

              <div className="space-y-3 pt-2">
                {(currentQ.options || []).map((opt: any, optIdx: number) => {
                  const optId = typeof opt === "object" ? opt.id : optIdx;
                  const optText = typeof opt === "object" ? opt.text : opt;
                  const selected = answers[currentQ.id] === optId;
                  return (
                    <div
                      key={optId}
                      onClick={() => handleSelectOption(optId)}
                      className={`p-4 rounded-xl border transition-all cursor-pointer flex items-center gap-3 ${
                        selected
                          ? "bg-teal-950 border-teal-500 text-teal-200 font-bold"
                          : "bg-slate-900 border-slate-800 text-slate-300 hover:border-slate-700"
                      }`}
                    >
                      <span className={`w-7 h-7 rounded-lg font-bold text-xs flex items-center justify-center ${selected ? "bg-teal-600 text-white" : "bg-slate-800 text-slate-400"}`}>
                        {String.fromCharCode(65 + optIdx)}
                      </span>
                      <span className="text-xs">{optText}</span>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="pt-6 border-t border-slate-800 flex items-center justify-between">
              <button
                type="button"
                onClick={() =>
                  setMarkedForReview((prev) => ({ ...prev, [currentQ.id]: !prev[currentQ.id] }))
                }
                className="px-4 py-2.5 rounded-xl bg-slate-900 border border-slate-800 text-xs font-bold flex items-center gap-1.5"
              >
                <Bookmark className="w-4 h-4" />
                <span>{markedForReview[currentQ.id] ? "Marked for Review" : "Mark for Review"}</span>
              </button>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={currentIndex === 0}
                  onClick={() => setCurrentIndex((i) => Math.max(i - 1, 0))}
                  className="px-5 py-2.5 rounded-xl bg-slate-900 border border-slate-800 text-xs font-bold disabled:opacity-50 flex items-center gap-1"
                >
                  <ChevronLeft className="w-4 h-4" />
                  <span>Previous</span>
                </button>
                <button
                  type="button"
                  disabled={currentIndex === questions.length - 1}
                  onClick={() => setCurrentIndex((i) => Math.min(i + 1, questions.length - 1))}
                  className="px-6 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white font-bold text-xs flex items-center gap-1"
                >
                  <span>Next</span>
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          </main>

          <aside className="lg:col-span-4 p-6 space-y-4 bg-slate-900/60">
            <h3 className="font-extrabold text-sm text-white">Question Palette</h3>
            <div className="grid grid-cols-5 gap-2.5">
              {questions.map((q, idx) => {
                const isAns = answers[q.id] !== undefined;
                const isMarked = markedForReview[q.id];
                return (
                  <button
                    key={q.id}
                    type="button"
                    onClick={() => setCurrentIndex(idx)}
                    className={`h-10 rounded-xl border text-xs font-bold ${
                      isMarked
                        ? "bg-purple-600 border-purple-500 text-white"
                        : isAns
                        ? "bg-emerald-600 border-emerald-500 text-white"
                        : "bg-slate-800 border-slate-700 text-slate-400"
                    } ${idx === currentIndex ? "ring-2 ring-teal-400" : ""}`}
                  >
                    {idx + 1}
                  </button>
                );
              })}
            </div>
          </aside>
        </div>
      )}

      {showSubmitModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-md flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-md w-full p-6 space-y-5 text-center">
            <AlertTriangle className="w-10 h-10 text-rose-400 mx-auto" />
            <h3 className="text-xl font-extrabold">Submit Mock Examination?</h3>
            <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 text-xs space-y-2 text-left">
              <div className="flex justify-between">
                <span className="text-slate-400">Total Questions:</span>
                <span className="font-bold">{questions.length}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Answered:</span>
                <span className="font-bold text-emerald-400">{Object.keys(answers).length}</span>
              </div>
            </div>
            <div className="flex justify-end gap-3">
              <button type="button" onClick={() => setShowSubmitModal(false)} className="px-5 py-2.5 rounded-xl border border-slate-700 text-xs font-bold">
                Cancel
              </button>
              <button
                type="button"
                disabled={submitting}
                onClick={handleFinalSubmit}
                className="px-6 py-2.5 rounded-xl bg-rose-600 text-white font-bold text-xs"
              >
                {submitting ? "Grading..." : "Confirm & Submit"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function MockSimulationPage() {
  return (
    <Suspense fallback={<div className="p-8 text-xs text-slate-400">Loading CBT Simulation...</div>}>
      <MockSimulationContent />
    </Suspense>
  );
}
