"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { Calendar as CalendarIcon, Sparkles, Target, AlertCircle, RotateCw } from "lucide-react";
import { fetchPlannerOverview, togglePlannerTask, PlannerOverview } from "@/services/fmge_planner";
import { authenticatedFetch } from "@/lib/api";

export default function StudyPlannerHubPage() {
  const [overview, setOverview] = useState<PlannerOverview | null>(null);
  const [selectedMode, setSelectedMode] = useState("Standard 120-Day");
  const [targetDate, setTargetDate] = useState("2026-12-20");
  const [dailyHours, setDailyHours] = useState(4);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadOverview = () => {
    setLoading(true);
    fetchPlannerOverview()
      .then((res) => setOverview(res))
      .catch((err) => setError(err?.message || "Failed to load study planner."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadOverview();
  }, []);

  const handleGenerate = async () => {
    setGenerating(true);
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/study-planner/generate", {
        method: "POST",
        body: JSON.stringify({
          mode: selectedMode,
          target_exam_date: targetDate,
          daily_hours_target: dailyHours,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "AI Study Plan generation failed.");
      loadOverview();
    } catch (err: any) {
      setError(err?.message || "Could not generate study plan.");
    } finally {
      setGenerating(false);
    }
  };

  const handleToggle = async (taskId: string, currentCompleted: boolean) => {
    setError(null);
    try {
      const ok = await togglePlannerTask("", taskId, !currentCompleted);
      if (!ok) throw new Error("Failed to toggle task.");
      loadOverview();
    } catch (err: any) {
      setError(err?.message || "Update failed.");
    }
  };

  const tasks = overview?.daily_tasks || (overview as any)?.tasks || [];

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-7xl">
        <div className="glass-panel p-8 rounded-3xl border border-teal-200 dark:border-slate-800 bg-gradient-to-r from-teal-900 via-slate-900 to-slate-950 text-white space-y-4">
          <span className="text-xs font-bold text-teal-300 bg-teal-950 px-3 py-1 rounded-full border border-teal-800">
            AI Adaptive Study Planner
          </span>
          <h1 className="text-3xl font-extrabold">Personalized FMGE Revision Schedule</h1>
          <div className="flex flex-wrap gap-3 pt-2">
            <Link href="/planner/calendar" className="px-4 py-2 rounded-xl bg-white/10 hover:bg-white/20 text-xs font-bold flex items-center gap-1.5">
              <CalendarIcon className="w-4 h-4" />
              <span>Study Calendar</span>
            </Link>
            <Link href="/planner/goals" className="px-4 py-2 rounded-xl bg-white/10 hover:bg-white/20 text-xs font-bold flex items-center gap-1.5">
              <Target className="w-4 h-4" />
              <span>Study Goals</span>
            </Link>
            <Link href="/revision" className="px-4 py-2 rounded-xl bg-white/10 hover:bg-white/20 text-xs font-bold flex items-center gap-1.5">
              <RotateCw className="w-4 h-4" />
              <span>Spaced Repetition</span>
            </Link>
          </div>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4 text-xs">
          <h3 className="font-extrabold text-sm">Generate AI Study Plan</h3>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <select
              value={selectedMode}
              onChange={(e) => setSelectedMode(e.target.value)}
              className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
            >
              <option value="Fast Track 60-Day">Fast Track 60-Day</option>
              <option value="Standard 120-Day">Standard 120-Day</option>
              <option value="Long-Term 9-Month">Long-Term 9-Month</option>
            </select>
            <input
              type="date"
              value={targetDate}
              onChange={(e) => setTargetDate(e.target.value)}
              className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
            />
            <input
              type="number"
              min={1}
              max={16}
              value={dailyHours}
              onChange={(e) => setDailyHours(Number(e.target.value))}
              className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
            />
          </div>
          <button
            type="button"
            disabled={generating}
            onClick={handleGenerate}
            className="px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white font-bold flex items-center gap-1.5"
          >
            <Sparkles className="w-4 h-4" />
            <span>{generating ? "Generating AI Roadmap..." : "Generate AI Study Plan"}</span>
          </button>
        </div>

        <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
          <h3 className="font-extrabold text-base">Scheduled Study Tasks</h3>
          {loading ? (
            <div className="text-xs text-slate-500">Loading planner tasks...</div>
          ) : tasks.length === 0 ? (
            <div className="text-xs text-slate-500">No study plan generated yet. Click Generate AI Study Plan above.</div>
          ) : (
            <div className="space-y-3">
              {tasks.map((task: any) => (
                <div
                  key={task.id}
                  onClick={() => handleToggle(task.id, task.completed)}
                  className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 flex items-center justify-between cursor-pointer"
                >
                  <div className="flex items-center gap-3">
                    <input type="checkbox" checked={task.completed} readOnly className="accent-teal-600" />
                    <div>
                      <span className="text-[10px] font-bold text-teal-600">{task.subject}</span>
                      <h4 className={`font-bold text-xs ${task.completed ? "line-through text-slate-400" : ""}`}>{task.title}</h4>
                    </div>
                  </div>
                  <span className="text-xs text-slate-400">{task.scheduled_date}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </SidebarLayout>
  );
}
