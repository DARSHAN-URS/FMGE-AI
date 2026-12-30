"use client";

import React, { useEffect, useState } from "react";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { Trophy, AlertCircle } from "lucide-react";
import { fetchLeaderboard } from "@/services/fmge_mocks";

interface LeaderboardEntry {
  rank: number;
  user_id: string;
  student_name: string;
  medical_college: string;
  score: number;
  max_marks: number;
  accuracy_pct: number;
  mock_title: string;
}

export default function LeaderboardPage() {
  const [ranks, setRanks] = useState<LeaderboardEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchLeaderboard()
      .then((list) => setRanks(list || []))
      .catch((err) => setError(err?.message || "Failed to load leaderboard."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-4xl">
        <div>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Candidate Leaderboards</h1>
          <p className="text-xs text-slate-500">Live rankings based on verified completed mock test scores.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading leaderboard...</div>
        ) : ranks.length === 0 ? (
          <div className="p-8 rounded-2xl border border-slate-200 dark:border-slate-800 text-center space-y-2">
            <Trophy className="w-8 h-8 text-amber-400 mx-auto" />
            <p className="text-xs text-slate-500">No completed mock attempts on the leaderboard yet.</p>
          </div>
        ) : (
          <>
            <div className="glass-panel p-8 rounded-3xl border border-amber-200 dark:border-slate-800 bg-slate-900 text-white space-y-6 shadow-2xl">
              <div className="text-center space-y-1">
                <Trophy className="w-10 h-10 text-amber-400 mx-auto" />
                <h2 className="text-xl font-extrabold">Top Verified Mock Performers</h2>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
                {ranks.slice(0, 3).map((r) => (
                  <div
                    key={`${r.rank}-${r.user_id}`}
                    className={`p-4 rounded-2xl border text-center space-y-2 ${
                      r.rank === 1
                        ? "bg-amber-950/80 border-amber-500 ring-2 ring-amber-500/30"
                        : "bg-slate-800/80 border-slate-700"
                    }`}
                  >
                    <div className="w-8 h-8 rounded-full bg-amber-500 text-slate-950 font-black text-sm flex items-center justify-center mx-auto">
                      #{r.rank}
                    </div>
                    <h4 className="font-bold text-xs text-white truncate">{r.student_name}</h4>
                    <p className="text-[10px] text-slate-400 truncate">{r.medical_college}</p>
                    <div className="text-xs font-black text-amber-300">
                      {r.score} / {r.max_marks}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-2">
              {ranks.map((r) => (
                <div
                  key={`${r.rank}-${r.user_id}-row`}
                  className="p-4 rounded-xl border bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 flex items-center justify-between"
                >
                  <div className="flex items-center gap-3">
                    <span className="w-6 font-black text-xs text-slate-400">#{r.rank}</span>
                    <div>
                      <h4 className="text-xs font-bold text-slate-900 dark:text-white">{r.student_name}</h4>
                      <p className="text-[10px] text-slate-500">
                        {r.medical_college} • {r.mock_title}
                      </p>
                    </div>
                  </div>

                  <div className="text-right">
                    <div className="text-xs font-black text-teal-600">
                      {r.score} / {r.max_marks}
                    </div>
                    <span className="text-[10px] text-slate-400 font-semibold">{r.accuracy_pct}%</span>
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    </SidebarLayout>
  );
}
