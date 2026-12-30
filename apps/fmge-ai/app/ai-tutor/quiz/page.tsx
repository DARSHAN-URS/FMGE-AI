"use client";

import React, { useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, Sparkles, AlertCircle, CheckCircle2 } from "lucide-react";
import { generateTutorQuiz } from "@/services/fmge_tutor";
import { useAuth } from "@/components/common/AuthContext";

export default function AIQuizPage() {
  const { user } = useAuth();
  const [topic, setTopic] = useState("");
  const [questions, setQuestions] = useState<any[]>([]);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!topic.trim()) return;
    setLoading(true);
    setError(null);
    setAnswers({});
    try {
      const list = await generateTutorQuiz({
        user_id: user?.id || "",
        topic: topic.trim(),
        count: 5,
      });
      setQuestions(list);
    } catch (err: any) {
      setError(err?.message || "Failed to generate AI quiz.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-4xl">
        <Link href="/ai-tutor" className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 hover:text-teal-600">
          <ArrowLeft className="w-4 h-4" />
          <span>Back to AI Tutor Workspace</span>
        </Link>

        <div>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">AI Generated Mini Quiz</h1>
          <p className="text-xs text-slate-500">Generate NBE-style clinical vignettes on demand for any topic.</p>
        </div>

        <form onSubmit={handleGenerate} className="flex gap-2">
          <input
            type="text"
            required
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Enter topic (e.g. Cardiac Arrhythmias, Cranial Nerves, Immunization)..."
            className="flex-1 px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs"
          />
          <button
            type="submit"
            disabled={loading}
            className="px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white font-bold text-xs flex items-center gap-1.5"
          >
            <Sparkles className="w-4 h-4" />
            <span>{loading ? "Generating..." : "Generate Quiz"}</span>
          </button>
        </form>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="space-y-4">
          {questions.map((q, qIdx) => {
            const picked = answers[qIdx];
            const revealed = picked !== undefined;
            return (
              <div key={qIdx} className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-3">
                <div className="text-xs font-bold text-teal-600">
                  Question {qIdx + 1} of {questions.length}
                </div>
                <p className="text-xs font-semibold text-slate-900 dark:text-white">{q.question_stem}</p>
                <div className="space-y-2">
                  {(q.options || []).map((opt: string, optIdx: number) => (
                    <button
                      key={optIdx}
                      disabled={revealed}
                      onClick={() => setAnswers((prev) => ({ ...prev, [qIdx]: optIdx }))}
                      className={`w-full text-left p-3 rounded-xl text-xs border ${
                        revealed
                          ? optIdx === q.correct_option
                            ? "bg-emerald-50 border-emerald-500 font-bold text-emerald-900"
                            : picked === optIdx
                            ? "bg-rose-50 border-rose-500 text-rose-900"
                            : "bg-white dark:bg-slate-900 border-slate-200"
                          : "bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800"
                      }`}
                    >
                      {opt}
                    </button>
                  ))}
                </div>
                {revealed && (
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900 text-xs space-y-1">
                    <div className="font-bold flex items-center gap-1 text-teal-600">
                      <CheckCircle2 className="w-4 h-4" />
                      <span>{picked === q.correct_option ? "Correct" : "Review Explanation"}</span>
                    </div>
                    <p className="text-slate-600 dark:text-slate-300">{q.explanation}</p>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </SidebarLayout>
  );
}
