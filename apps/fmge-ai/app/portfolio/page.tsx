"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, Download, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function StudentPortfolioPage() {
  const [portfolio, setPortfolio] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/achievements/portfolio")
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to load portfolio.");
        setPortfolio(data.portfolio);
      })
      .catch((err) => setError(err?.message || "Could not load academic portfolio."))
      .finally(() => setLoading(false));
  }, []);

  const handleExport = async () => {
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/achievements/export");
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Export failed.");
      const blob = new Blob([data.serialized_json], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = data.filename || "fmge_portfolio.json";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      setError(err?.message || "Could not export portfolio.");
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-5xl">
        <Link href="/achievements" className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 hover:text-teal-600">
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Achievements Hub</span>
        </Link>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading || !portfolio ? (
          <div className="text-xs text-slate-500">Loading academic portfolio...</div>
        ) : (
          <>
            <div className="glass-panel p-8 rounded-3xl border border-teal-200 dark:border-slate-800 bg-slate-900 text-white flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
              <div className="space-y-2">
                <span className="text-xs font-bold text-teal-300 bg-teal-950 px-3 py-1 rounded-full border border-teal-800">
                  Verified Medical Student Portfolio
                </span>
                <h1 className="text-3xl font-extrabold tracking-tight">{portfolio.student_name}</h1>
                <p className="text-xs text-slate-300">
                  {portfolio.medical_college} ({portfolio.country_of_study}) • Target: {portfolio.target_exam}
                </p>
              </div>
              <button
                onClick={handleExport}
                className="px-6 py-3 rounded-xl bg-teal-500 hover:bg-teal-400 text-slate-950 font-bold text-xs flex items-center gap-2 shrink-0"
              >
                <Download className="w-4 h-4" />
                <span>Export Portfolio JSON</span>
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Level &amp; XP</span>
                <div className="text-2xl font-black text-teal-600">{portfolio.xp} XP</div>
                <span className="text-[11px] text-slate-500">Level {portfolio.level} ({portfolio.level_name})</span>
              </div>
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Questions Solved</span>
                <div className="text-2xl font-black">{portfolio.stats?.questions_solved || 0}</div>
              </div>
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Mocks Passed</span>
                <div className="text-2xl font-black text-emerald-600">{portfolio.stats?.mocks_passed || 0}</div>
              </div>
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Certificates</span>
                <div className="text-2xl font-black text-amber-500">{(portfolio.certificates || []).length}</div>
              </div>
            </div>
          </>
        )}
      </div>
    </SidebarLayout>
  );
}
