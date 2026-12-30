"use client";

import React, { useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, Sparkles, AlertCircle } from "lucide-react";
import { generateTutorFlashcards, Flashcard } from "@/services/fmge_tutor";
import { useAuth } from "@/components/common/AuthContext";

export default function AIFlashcardsPage() {
  const { user } = useAuth();
  const [topic, setTopic] = useState("");
  const [cards, setCards] = useState<Flashcard[]>([]);
  const [flipped, setFlipped] = useState<Record<number, boolean>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!topic.trim()) return;
    setLoading(true);
    setError(null);
    setFlipped({});
    try {
      const list = await generateTutorFlashcards({
        user_id: user?.id || "",
        topic: topic.trim(),
        count: 6,
      });
      setCards(list);
    } catch (err: any) {
      setError(err?.message || "Failed to generate flashcards from AI engine.");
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
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">AI Generated Flashcards</h1>
          <p className="text-xs text-slate-500">Generate spaced-repetition active recall flashcards on any FMGE topic.</p>
        </div>

        <form onSubmit={handleGenerate} className="flex gap-2">
          <input
            type="text"
            required
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Enter high-yield topic (e.g. Digoxin toxicity, Acute Pancreatitis, TB Drugs)..."
            className="flex-1 px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs"
          />
          <button
            type="submit"
            disabled={loading}
            className="px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white font-bold text-xs flex items-center gap-1.5"
          >
            <Sparkles className="w-4 h-4" />
            <span>{loading ? "Generating..." : "Generate Flashcards"}</span>
          </button>
        </form>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {cards.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {cards.map((c: any, i) => (
              <div
                key={i}
                onClick={() => setFlipped((prev) => ({ ...prev, [i]: !prev[i] }))}
                className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-3 cursor-pointer text-center min-h-[180px] flex flex-col justify-center items-center"
              >
                {!flipped[i] ? (
                  <div className="space-y-1">
                    <span className="text-[10px] font-bold text-teal-600 uppercase">Question • Tap to Flip</span>
                    <h4 className="font-extrabold text-sm text-slate-900 dark:text-white">{c.front || c.q}</h4>
                  </div>
                ) : (
                  <div className="space-y-1">
                    <span className="text-[10px] font-bold text-emerald-600 uppercase">Answer</span>
                    <p className="text-xs font-bold text-slate-800 dark:text-slate-200">{c.back || c.a}</p>
                    {c.high_yield_pearl && (
                      <p className="text-[11px] text-teal-600 pt-1">{c.high_yield_pearl}</p>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </SidebarLayout>
  );
}
