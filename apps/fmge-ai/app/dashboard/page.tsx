"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import {
  Stethoscope, Sparkles, CheckCircle2, Calendar,
  BookOpen, Bot, Zap, AlertCircle, Clock
} from "lucide-react";
import { fetchDashboardOverview, toggleTaskComplete, OverviewData } from "@/services/fmge_dashboard";

export default function DashboardPage() {
  const [data, setData] = useState<OverviewData | null>(null);
  const [tasks, setTasks] = useState<Array<{ id: string; title: string; subtitle: string; estimated_mins?: number; completed: boolean }>>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchDashboardOverview()
      .then((resData) => {
        if (resData.success) {
          setData(resData);
          setTasks(resData.daily_targets || []);
        } else {
          setError("Could not load dashboard overview.");
        }
      })
      .catch((err) => {
        setError(err?.message || "Failed to connect to FMGE dashboard backend.");
      })
      .finally(() => setLoading(false));
  }, []);

  const toggleTask = async (id: string) => {
    const current = tasks.find((t) => t.id === id);
    const nextCompleted = !current?.completed;
    setTasks((prev) => prev.map((t) => (t.id === id ? { ...t, completed: nextCompleted } : t)));
    try {
      await toggleTaskComplete(id, nextCompleted);
    } catch (err: any) {
      setError(err?.message || "Failed to save task status.");
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-8">
        {error && (
          <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading || !data ? (
          <div className="p-8 rounded-2xl border border-slate-200 dark:border-slate-800 text-xs text-slate-500">
            {loading ? "Loading your FMGE dashboard metrics from PostgreSQL..." : "Dashboard data unavailable."}
          </div>
        ) : (
          <>
            <div className="glass-panel p-6 sm:p-8 rounded-3xl border border-teal-100 dark:border-slate-800 bg-gradient-to-r from-teal-900 via-slate-900 to-slate-950 text-white relative overflow-hidden shadow-2xl">
              <div className="relative z-10 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
                <div className="space-y-2 max-w-2xl">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-teal-300 bg-teal-950/80 border border-teal-800 px-3 py-1 rounded-full">
                      Target: {data.student.target_exam}
                    </span>
                    <span className="text-xs font-bold text-amber-400 bg-amber-950/80 border border-amber-800 px-3 py-1 rounded-full flex items-center gap-1">
                      <Zap className="w-3.5 h-3.5 fill-amber-400" />
                      {data.student.study_streak_days}-Day Streak
                    </span>
                  </div>
                  <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
                    Welcome back, {data.student.name}!
                  </h1>
                  <p className="text-xs text-slate-300">
                    {data.student.medical_college} • Plan: <strong className="text-teal-300">{data.student.subscription_plan}</strong>
                  </p>
                </div>

                <div className="p-4 rounded-2xl bg-white/10 backdrop-blur-md border border-white/15 text-center shrink-0 min-w-[160px]">
                  <div className="text-3xl font-black text-teal-400">{data.readiness_score.overall_pct}%</div>
                  <div className="text-[10px] font-extrabold uppercase tracking-wider text-slate-300 mt-1">
                    Live Readiness
                  </div>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
              <div className="lg:col-span-7 glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Sparkles className="w-5 h-5 text-teal-600 dark:text-teal-400" />
                    <h3 className="font-extrabold text-base text-slate-900 dark:text-white">FMGE Readiness Score</h3>
                  </div>
                  <span className="text-xs font-bold text-teal-600 bg-teal-50 dark:bg-teal-950 px-2.5 py-1 rounded-full border border-teal-200">
                    {data.readiness_score.trend}
                  </span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 items-center pt-2">
                  <div className="p-4 rounded-xl bg-teal-50/80 dark:bg-teal-950/80 border border-teal-200 dark:border-teal-800 text-center space-y-1">
                    <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                      Estimated FMGE Marks
                    </span>
                    <div className="text-3xl font-black text-teal-700 dark:text-teal-300">
                      {data.readiness_score.estimated_marks}
                    </div>
                    <div className="text-[11px] font-bold flex items-center justify-center gap-1 text-slate-600 dark:text-slate-300">
                      <CheckCircle2 className="w-3.5 h-3.5 text-teal-600" />
                      <span>{data.readiness_score.cutoff_met ? "Above 150 Cutoff" : "Target: 150+ Marks"}</span>
                    </div>
                  </div>

                  <div className="space-y-2.5 text-xs font-semibold">
                    <div>
                      <div className="flex justify-between mb-1">
                        <span>QBank Mastery</span>
                        <span className="text-teal-600">{data.readiness_score.subject_mastery_pct}%</span>
                      </div>
                      <div className="w-full bg-slate-200 dark:bg-slate-800 rounded-full h-1.5">
                        <div className="bg-teal-500 h-1.5 rounded-full" style={{ width: `${data.readiness_score.subject_mastery_pct}%` }} />
                      </div>
                    </div>

                    <div>
                      <div className="flex justify-between mb-1">
                        <span>Clinical Reasoning</span>
                        <span className="text-emerald-600">{data.readiness_score.clinical_reasoning_pct}%</span>
                      </div>
                      <div className="w-full bg-slate-200 dark:bg-slate-800 rounded-full h-1.5">
                        <div className="bg-emerald-500 h-1.5 rounded-full" style={{ width: `${data.readiness_score.clinical_reasoning_pct}%` }} />
                      </div>
                    </div>

                    <div>
                      <div className="flex justify-between mb-1">
                        <span>Pacing Efficiency</span>
                        <span className="text-indigo-600">{data.readiness_score.time_management_pct}%</span>
                      </div>
                      <div className="w-full bg-slate-200 dark:bg-slate-800 rounded-full h-1.5">
                        <div className="bg-indigo-500 h-1.5 rounded-full" style={{ width: `${data.readiness_score.time_management_pct}%` }} />
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <div className="lg:col-span-5 grid grid-cols-2 gap-4">
                <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                  <span className="text-[10px] font-bold text-slate-400 uppercase">Questions Solved</span>
                  <div className="text-2xl font-black text-slate-900 dark:text-white">
                    {data.overall_progress.questions_solved}
                  </div>
                  <span className="text-[11px] text-slate-500">out of {data.overall_progress.total_qbank} in DB</span>
                </div>

                <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                  <span className="text-[10px] font-bold text-slate-400 uppercase">Mocks Completed</span>
                  <div className="text-2xl font-black text-slate-900 dark:text-white">
                    {data.overall_progress.mock_tests_completed}
                  </div>
                  <span className="text-[11px] text-slate-500">Completed CBT Sessions</span>
                </div>

                <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                  <span className="text-[10px] font-bold text-slate-400 uppercase">Subjects Practiced</span>
                  <div className="text-2xl font-black text-slate-900 dark:text-white">
                    {data.overall_progress.subjects_completed} / {data.overall_progress.total_subjects}
                  </div>
                  <span className="text-[11px] text-slate-500">Across 19 NBE Subjects</span>
                </div>

                <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
                  <span className="text-[10px] font-bold text-slate-400 uppercase">Coverage</span>
                  <div className="text-2xl font-black text-teal-600">{data.overall_progress.course_completion_pct}%</div>
                  <span className="text-[11px] text-slate-500">Subject Coverage</span>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
              <div className="lg:col-span-7 glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="font-extrabold text-base text-slate-900 dark:text-white flex items-center gap-2">
                    <Calendar className="w-5 h-5 text-teal-600" />
                    <span>Daily Target Checklist</span>
                  </h3>
                  <Link href="/planner" className="text-xs font-bold text-teal-600 hover:underline">
                    Manage in Study Planner &rarr;
                  </Link>
                </div>

                {tasks.length === 0 ? (
                  <div className="p-4 rounded-xl border border-dashed border-slate-300 dark:border-slate-700 text-xs text-slate-500">
                    No tasks scheduled yet.{" "}
                    <Link href="/planner" className="text-teal-600 font-bold hover:underline">
                      Generate an AI Study Plan
                    </Link>
                    .
                  </div>
                ) : (
                  <div className="space-y-3">
                    {tasks.map((task) => (
                      <div
                        key={task.id}
                        onClick={() => toggleTask(task.id)}
                        className={`p-4 rounded-xl border transition-all cursor-pointer flex items-start gap-3 ${
                          task.completed
                            ? "bg-emerald-50/60 dark:bg-emerald-950/40 border-emerald-300 dark:border-emerald-800 opacity-75"
                            : "bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 hover:border-teal-500"
                        }`}
                      >
                        <input type="checkbox" checked={task.completed} readOnly className="mt-1 w-4 h-4 accent-teal-600" />
                        <div className="flex-1">
                          <h4 className={`font-bold text-xs ${task.completed ? "line-through text-slate-500" : "text-slate-900 dark:text-white"}`}>
                            {task.title}
                          </h4>
                          <p className="text-[11px] text-slate-500 mt-0.5">{task.subtitle}</p>
                        </div>
                        <span className="text-[11px] font-bold text-slate-400">{task.estimated_mins || 30} mins</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="lg:col-span-5 space-y-3">
                <h3 className="font-extrabold text-base text-slate-900 dark:text-white">Quick Actions</h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <Link href="/qbank" className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-teal-500 space-y-1">
                    <div className="w-8 h-8 rounded-lg bg-teal-50 dark:bg-teal-950 text-teal-600 flex items-center justify-center">
                      <BookOpen className="w-4 h-4" />
                    </div>
                    <h4 className="font-bold text-xs">Solve QBank</h4>
                    <p className="text-[10px] text-slate-500">NBE Clinical Vignettes</p>
                  </Link>

                  <Link href="/mocks" className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-teal-500 space-y-1">
                    <div className="w-8 h-8 rounded-lg bg-teal-50 dark:bg-teal-950 text-teal-600 flex items-center justify-center">
                      <Clock className="w-4 h-4" />
                    </div>
                    <h4 className="font-bold text-xs">CBT Mock Exam</h4>
                    <p className="text-[10px] text-slate-500">Timed NBE Sessions</p>
                  </Link>

                  <Link href="/ai-tutor" className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-teal-500 space-y-1">
                    <div className="w-8 h-8 rounded-lg bg-teal-50 dark:bg-teal-950 text-teal-600 flex items-center justify-center">
                      <Bot className="w-4 h-4" />
                    </div>
                    <h4 className="font-bold text-xs">Ask AI Tutor</h4>
                    <p className="text-[10px] text-slate-500">24/7 Medical Doubt Solver</p>
                  </Link>

                  <Link href="/clinical-cases" className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-teal-500 space-y-1">
                    <div className="w-8 h-8 rounded-lg bg-teal-50 dark:bg-teal-950 text-teal-600 flex items-center justify-center">
                      <Stethoscope className="w-4 h-4" />
                    </div>
                    <h4 className="font-bold text-xs">Clinical Cases</h4>
                    <p className="text-[10px] text-slate-500">Virtual Patient Simulator</p>
                  </Link>
                </div>
              </div>
            </div>
          </>
        )}
      </div>
    </SidebarLayout>
  );
}
