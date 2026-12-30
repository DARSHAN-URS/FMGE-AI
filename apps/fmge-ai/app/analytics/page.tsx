"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { Download, Users, Globe, ArrowRight, AlertCircle, Sliders } from "lucide-react";
import {
  fetchAnalyticsOverview,
  fetchSubjectMatrix,
  fetchAnalyticsRecommendations,
  fetchCountryGapAnalysis,
} from "@/services/fmge_analytics";
import { authenticatedFetch } from "@/lib/api";

export default function PerformanceAnalyticsPage() {
  const [overview, setOverview] = useState<any>(null);
  const [matrix, setMatrix] = useState<any[]>([]);
  const [recs, setRecs] = useState<any[]>([]);
  const [countryGap, setCountryGap] = useState<any>(null);
  const [selectedCountry, setSelectedCountry] = useState("Georgia");
  const [extraHours, setExtraHours] = useState(2);
  const [extraMocks, setExtraMocks] = useState(2);
  const [simResult, setSimResult] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      fetchAnalyticsOverview(),
      fetchSubjectMatrix(),
      fetchAnalyticsRecommendations(),
    ])
      .then(([ovData, matData, recData]) => {
        setOverview(ovData);
        setMatrix(matData || []);
        setRecs(recData || []);
      })
      .catch((err) => setError(err?.message || "Failed to load performance analytics."))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    fetchCountryGapAnalysis(selectedCountry)
      .then((res) => setCountryGap(res))
      .catch(() => {});
  }, [selectedCountry]);

  useEffect(() => {
    authenticatedFetch("/api/fmge/analytics/predict-pass", {
      method: "POST",
      body: JSON.stringify({
        target_daily_hours: extraHours,
        target_mocks_count: extraMocks,
      }),
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((res) => {
        if (res) setSimResult(res);
      })
      .catch(() => {});
  }, [extraHours, extraMocks]);

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-7xl">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Performance Analytics</h1>
            <p className="text-xs text-slate-500">Real-time subject mastery, pass prediction, and gap analysis from your DB attempts.</p>
          </div>
          <div className="flex gap-2">
            <Link href="/analytics/reports" className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-bold flex items-center gap-1.5">
              <Download className="w-4 h-4 text-teal-600" />
              <span>Export Reports</span>
            </Link>
            <Link href="/analytics/faculty" className="px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-bold flex items-center gap-1.5">
              <Users className="w-4 h-4 text-teal-400" />
              <span>Faculty Cohort</span>
            </Link>
          </div>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading || !overview ? (
          <div className="text-xs text-slate-500">Loading analytics from PostgreSQL...</div>
        ) : (
          <>
            <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 text-xs">
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-slate-400 font-bold uppercase text-[10px]">Questions Solved</span>
                <div className="text-2xl font-black">{overview.total_questions_solved ?? 0}</div>
              </div>
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-slate-400 font-bold uppercase text-[10px]">QBank Accuracy</span>
                <div className="text-2xl font-black text-teal-600">{overview.qbank_accuracy_pct ?? 0}%</div>
              </div>
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-slate-400 font-bold uppercase text-[10px]">Predicted Marks</span>
                <div className="text-2xl font-black">{overview.predicted_score ?? 0} / 300</div>
              </div>
              <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                <span className="text-slate-400 font-bold uppercase text-[10px]">Pass Probability</span>
                <div className="text-2xl font-black text-emerald-600">{overview.pass_probability_pct ?? 0}%</div>
              </div>
            </div>

            <div className="glass-panel p-6 rounded-3xl border border-teal-200 dark:border-slate-800 space-y-4">
              <div className="flex items-center gap-2">
                <Sliders className="w-5 h-5 text-teal-600" />
                <h3 className="font-extrabold text-base">Score Projection Modeler</h3>
              </div>
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center text-xs">
                <div className="lg:col-span-8 space-y-4">
                  <div>
                    <div className="flex justify-between font-bold mb-1">
                      <span>Extra Daily Study Hours</span>
                      <span className="text-teal-600">+{extraHours} hrs/day</span>
                    </div>
                    <input type="range" min={0} max={6} value={extraHours} onChange={(e) => setExtraHours(Number(e.target.value))} className="w-full accent-teal-600" />
                  </div>
                  <div>
                    <div className="flex justify-between font-bold mb-1">
                      <span>Additional Full CBT Mocks</span>
                      <span className="text-teal-600">+{extraMocks} Mocks</span>
                    </div>
                    <input type="range" min={0} max={8} value={extraMocks} onChange={(e) => setExtraMocks(Number(e.target.value))} className="w-full accent-teal-600" />
                  </div>
                </div>
                <div className="lg:col-span-4 p-6 rounded-2xl bg-teal-950 text-white text-center space-y-1">
                  <span className="text-[10px] font-bold uppercase text-teal-300">Projected Score</span>
                  <div className="text-3xl font-black text-emerald-400">
                    {simResult ? `${simResult.simulated_marks} / 300` : "—"}
                  </div>
                  <div className="text-xs text-teal-200">
                    Pass Likelihood: {simResult ? `${simResult.simulated_probability}%` : "—"}
                  </div>
                </div>
              </div>
            </div>

            <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Globe className="w-5 h-5 text-teal-600" />
                  <h3 className="font-extrabold text-base">Country Curriculum Gap Comparison</h3>
                </div>
                <select
                  value={selectedCountry}
                  onChange={(e) => setSelectedCountry(e.target.value)}
                  className="px-3 py-1.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs font-bold"
                >
                  <option value="Georgia">Georgia</option>
                  <option value="Russia">Russia</option>
                  <option value="Philippines">Philippines</option>
                  <option value="Kazakhstan">Kazakhstan</option>
                  <option value="Uzbekistan">Uzbekistan</option>
                </select>
              </div>
              {countryGap?.focus_areas && (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                  {countryGap.focus_areas.slice(0, 6).map((area: any) => (
                    <div key={area.subject} className="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 space-y-1">
                      <div className="font-bold">{area.subject} (~{area.weightage_qs} Qs)</div>
                      <div className="text-slate-500">Your Accuracy: {area.your_accuracy_pct}% (Gap: {area.gap_pct}%)</div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
              <h3 className="font-extrabold text-base">19-Subject Performance Matrix</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <thead className="bg-slate-100 dark:bg-slate-900 text-slate-500 font-bold uppercase text-[10px]">
                    <tr>
                      <th className="p-3">Subject</th>
                      <th className="p-3">Category</th>
                      <th className="p-3">Attempted</th>
                      <th className="p-3">Accuracy</th>
                      <th className="p-3">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {matrix.map((sub: any) => (
                      <tr key={sub.subject}>
                        <td className="p-3 font-bold">{sub.subject}</td>
                        <td className="p-3 text-slate-500">{sub.category}</td>
                        <td className="p-3">{sub.attempted}</td>
                        <td className="p-3 font-bold text-teal-600">{sub.accuracy_pct}%</td>
                        <td className="p-3 text-xs font-bold">{sub.status}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {recs.length > 0 && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {recs.map((rec: any) => (
                  <div key={rec.id} className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-4 text-xs">
                    <div>
                      <span className="text-[10px] font-bold text-rose-600 uppercase">{rec.priority}</span>
                      <h4 className="font-bold text-sm">{rec.title}</h4>
                      <p className="text-slate-500">{rec.reason}</p>
                    </div>
                    <Link href={rec.action_url || "/qbank"} className="px-4 py-2 rounded-xl bg-teal-600 text-white font-bold shrink-0 flex items-center gap-1">
                      <span>Go</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </Link>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </SidebarLayout>
  );
}
