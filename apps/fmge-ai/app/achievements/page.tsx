"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { Award, FileCheck, Trophy, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function AchievementsPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/achievements/overview")
      .then(async (res) => {
        const json = await res.json();
        if (!res.ok) throw new Error(json.detail || "Failed to load achievements.");
        setData(json);
      })
      .catch((err) => setError(err?.message || "Could not load achievements."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-7xl">
        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading || !data ? (
          <div className="text-xs text-slate-500">Loading progression from database...</div>
        ) : (
          <>
            <div className="glass-panel p-8 rounded-3xl border border-teal-200 dark:border-slate-800 bg-gradient-to-r from-teal-900 via-slate-900 to-slate-950 text-white flex flex-col md:flex-row items-start md:items-center justify-between gap-6 shadow-2xl">
              <div className="space-y-2">
                <span className="text-xs font-bold text-teal-300 bg-teal-950 px-3 py-1 rounded-full border border-teal-800">
                  Progression &amp; Milestones
                </span>
                <h1 className="text-3xl font-extrabold tracking-tight">
                  Level {data.level}: <span className="text-teal-400">{data.level_name}</span>
                </h1>
                <p className="text-xs text-slate-300">
                  Unlocked {data.unlocked_count} of {data.total_badges} verified milestones.
                </p>
              </div>

              <div className="p-5 rounded-2xl bg-white/10 border border-white/15 text-center shrink-0 min-w-[220px]">
                <span className="text-[10px] font-extrabold uppercase tracking-wider text-slate-300">Total Earned XP</span>
                <div className="text-3xl font-black text-teal-400 mt-1">
                  {data.xp} / {data.next_level_xp} XP
                </div>
              </div>
            </div>

            <div className="flex justify-end gap-3">
              <Link
                href="/certificates"
                className="px-4 py-2 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs font-bold flex items-center gap-1.5"
              >
                <FileCheck className="w-4 h-4 text-teal-600" />
                <span>Certificates</span>
              </Link>
              <Link
                href="/portfolio"
                className="px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-bold flex items-center gap-1.5"
              >
                <Trophy className="w-4 h-4 text-amber-400" />
                <span>Learning Portfolio</span>
              </Link>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {(data.badges || []).map((b: any) => (
                <div
                  key={b.id}
                  className={`glass-panel p-6 rounded-2xl border space-y-3 ${
                    b.unlocked ? "border-teal-200 dark:border-slate-800" : "border-slate-200 dark:border-slate-800 opacity-55"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <div
                      className={`w-10 h-10 rounded-xl flex items-center justify-center text-white ${
                        b.unlocked ? "bg-teal-600" : "bg-slate-700"
                      }`}
                    >
                      <Award className="w-5 h-5" />
                    </div>
                    <span className="text-[10px] font-bold text-amber-600 bg-amber-50 dark:bg-amber-950 px-2 py-0.5 rounded">
                      +{b.xp} XP
                    </span>
                  </div>
                  <h3 className="font-extrabold text-base text-slate-900 dark:text-white">{b.name}</h3>
                  <p className="text-xs text-slate-500">{b.desc}</p>
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    </SidebarLayout>
  );
}
