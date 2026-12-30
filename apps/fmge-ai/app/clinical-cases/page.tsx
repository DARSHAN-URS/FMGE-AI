"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { Play, Activity, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

interface ClinicalCaseItem {
  id: string;
  title: string;
  subject: string;
  organ_system: string;
  difficulty: string;
  is_emergency: boolean;
  patient: { name?: string; age?: number; sex?: string };
  chief_complaint: string;
  completed: boolean;
  best_score?: number | null;
}

export default function ClinicalCasesHubPage() {
  const [cases, setCases] = useState<ClinicalCaseItem[]>([]);
  const [selectedSubject, setSelectedSubject] = useState("All");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/clinical-cases/list")
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to load clinical cases.");
        setCases(data.cases || []);
      })
      .catch((err) => setError(err?.message || "Failed to reach clinical case service."))
      .finally(() => setLoading(false));
  }, []);

  const subjects = ["All", ...Array.from(new Set(cases.map((c) => c.subject)))];
  const filtered =
    selectedSubject === "All" ? cases : cases.filter((c) => c.subject === selectedSubject);

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-7xl">
        <div className="glass-panel p-8 rounded-3xl border border-teal-200 dark:border-slate-800 bg-gradient-to-r from-teal-900 via-slate-900 to-slate-950 text-white space-y-4 shadow-2xl">
          <span className="text-xs font-bold text-teal-300 bg-teal-950 px-3 py-1 rounded-full border border-teal-800">
            Interactive EMR Virtual Patient Simulator
          </span>
          <h1 className="text-3xl font-extrabold tracking-tight">
            AI Clinical Case Simulator &amp; <span className="text-teal-400">Medical Reasoning Engine</span>
          </h1>
          <p className="text-xs text-slate-300 max-w-2xl leading-relaxed">
            Interview AI virtual patients, examine organ systems, order labs, and submit a treatment plan for AI evaluation.
          </p>

          <div className="pt-2 flex flex-wrap gap-3">
            {cases[0] && (
              <Link
                href={`/clinical-cases/simulator?case_id=${encodeURIComponent(cases[0].id)}`}
                className="px-6 py-3 rounded-xl bg-teal-500 hover:bg-teal-400 text-slate-950 font-bold text-xs shadow-lg flex items-center gap-2"
              >
                <Play className="w-4 h-4 fill-slate-950" />
                <span>Start Featured Virtual Patient</span>
              </Link>
            )}
            <Link
              href="/clinical-cases/analytics"
              className="px-6 py-3 rounded-xl bg-white/10 hover:bg-white/20 text-white border border-white/20 font-bold text-xs flex items-center gap-2"
            >
              <Activity className="w-4 h-4 text-teal-300" />
              <span>Clinical Reasoning Analytics</span>
            </Link>
          </div>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="flex flex-wrap gap-2">
          {subjects.map((sub) => (
            <button
              key={sub}
              onClick={() => setSelectedSubject(sub)}
              className={`px-3.5 py-1.5 rounded-xl text-xs font-bold ${
                selectedSubject === sub
                  ? "bg-teal-600 text-white"
                  : "bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800"
              }`}
            >
              {sub}
            </button>
          ))}
        </div>

        {loading ? (
          <div className="text-xs text-slate-500">Loading virtual patient encounters...</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filtered.map((c) => (
              <div
                key={c.id}
                className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 flex flex-col justify-between space-y-4"
              >
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-[10px] font-bold">
                    <span className="text-teal-600 bg-teal-50 dark:bg-teal-950 px-2.5 py-0.5 rounded">{c.subject}</span>
                    {c.is_emergency && (
                      <span className="text-rose-700 bg-rose-100 px-2 py-0.5 rounded">Emergency</span>
                    )}
                  </div>
                  <h3 className="font-extrabold text-sm text-slate-900 dark:text-white">{c.title}</h3>
                  <p className="text-xs text-slate-500">{c.chief_complaint}</p>
                  {c.completed && c.best_score !== null && c.best_score !== undefined && (
                    <div className="text-xs font-bold text-emerald-600">Best Score: {c.best_score}%</div>
                  )}
                </div>

                <Link
                  href={`/clinical-cases/simulator?case_id=${encodeURIComponent(c.id)}`}
                  className="w-full py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white font-bold text-xs flex items-center justify-center gap-1.5"
                >
                  <Play className="w-4 h-4" />
                  <span>Open Patient EMR</span>
                </Link>
              </div>
            ))}
          </div>
        )}
      </div>
    </SidebarLayout>
  );
}
