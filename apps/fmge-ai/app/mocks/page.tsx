"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { Trophy, Play, Settings, History, AlertCircle } from "lucide-react";
import { fetchMockTemplates, MockTemplate } from "@/services/fmge_mocks";

export default function MocksHubPage() {
  const [templates, setTemplates] = useState<MockTemplate[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchMockTemplates()
      .then((list) => setTemplates(list))
      .catch((err) => setError(err?.message || "Failed to load mock test catalog."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-7xl">
        <div className="glass-panel p-8 rounded-3xl border border-teal-200 dark:border-slate-800 bg-gradient-to-r from-teal-900 via-slate-900 to-slate-950 text-white space-y-4 shadow-2xl">
          <span className="text-xs font-bold text-teal-300 bg-teal-950 px-3 py-1 rounded-full border border-teal-800">
            Official NBE Computer-Based Test (CBT) Simulator
          </span>
          <h1 className="text-3xl font-extrabold tracking-tight">
            FMGE AI <span className="text-teal-400">Mock Test Engine</span>
          </h1>
          <p className="text-xs text-slate-300 max-w-2xl leading-relaxed">
            Replicate the NBE CBT exam interface with timed question palettes, server auto-save, and live score reports.
          </p>

          <div className="pt-2 flex flex-wrap gap-3">
            <Link
              href="/mocks/builder"
              className="px-6 py-3 rounded-xl bg-teal-500 hover:bg-teal-400 text-slate-950 font-bold text-xs shadow-lg flex items-center gap-2"
            >
              <Settings className="w-4 h-4" />
              <span>Configure Custom Test</span>
            </Link>

            <Link
              href="/mocks/history"
              className="px-6 py-3 rounded-xl bg-white/10 hover:bg-white/20 text-white border border-white/20 font-bold text-xs flex items-center gap-2"
            >
              <History className="w-4 h-4 text-teal-300" />
              <span>Past Attempt History</span>
            </Link>

            <Link
              href="/mocks/leaderboard"
              className="px-6 py-3 rounded-xl bg-amber-500/20 hover:bg-amber-500/30 text-amber-300 border border-amber-500/40 font-bold text-xs flex items-center gap-2"
            >
              <Trophy className="w-4 h-4" />
              <span>View Leaderboard</span>
            </Link>
          </div>
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="space-y-4">
          <h2 className="text-xl font-extrabold text-slate-900 dark:text-white">Mock Test Catalog</h2>

          {loading ? (
            <div className="text-xs text-slate-500">Loading mock tests...</div>
          ) : templates.length === 0 ? (
            <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 text-xs text-slate-500">
              No mock templates available yet. Create one with Custom Test Builder.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {templates.map((t: any) => (
                <div
                  key={t.id}
                  className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 flex flex-col justify-between space-y-4"
                >
                  <div className="space-y-2">
                    <span className="text-[10px] font-bold uppercase px-2.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-700 dark:text-teal-300">
                      {t.type}
                    </span>
                    <h3 className="font-extrabold text-base text-slate-900 dark:text-white">{t.title}</h3>
                    <p className="text-xs text-slate-500">
                      {t.total_questions} Questions • {t.duration_mins} Mins • Cutoff: {t.pass_cutoff} Marks
                    </p>
                    {t.best_score !== null && t.best_score !== undefined && (
                      <div className="text-xs font-bold text-emerald-600">
                        Best Score: {t.best_score} / {t.total_questions}
                      </div>
                    )}
                  </div>

                  <Link
                    href={`/mocks/simulation?test_id=${encodeURIComponent(t.id)}`}
                    className="w-full py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white font-bold text-xs flex items-center justify-center gap-1.5"
                  >
                    <Play className="w-4 h-4" />
                    <span>Launch CBT Session</span>
                  </Link>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </SidebarLayout>
  );
}
