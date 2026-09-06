"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import {
  Stethoscope, Sparkles, CheckCircle2, Clock, Calendar, TrendingUp,
  BookOpen, Bot, Award, ArrowRight, ShieldCheck, Zap, AlertCircle
} from "lucide-react";

import { fetchDashboardOverview, toggleTaskComplete, OverviewData } from "@/services/fmge_dashboard";
import { useAuth } from "@/components/common/AuthContext";

const getInitialOverview = (profile: any, user: any): OverviewData => ({
  success: true,
  student: {
    name: profile?.full_name || user?.user_metadata?.full_name || "Dr. Rahul Sharma",
    medical_college: profile?.medical_college || user?.user_metadata?.medical_college || "Tbilisi State Medical University",
    country: profile?.country || user?.user_metadata?.country || "Georgia",
    target_exam: profile?.target_exam || "FMGE Dec 2026",
    days_until_exam: 94,
    study_streak_days: 7,
    daily_motivation: "Consistency is key. 150 questions daily bridges the pass cutoff threshold.",
    subscription_plan: "Pro Clinical Pass",
  },
  readiness_score: {
    overall_pct: 84.5,
    subject_mastery_pct: 82.0,
    clinical_reasoning_pct: 88.4,
    time_management_pct: 81.2,
    estimated_marks: "194 / 300",
    cutoff_met: true,
    trend: "+6.2% this week",
  },
  daily_targets: [
    { id: "task-1", title: "Solve 50 Pharmacology NBE Vignettes", subtitle: "Autonomic & Antimicrobial agents", estimated_mins: 45, completed: false },
    { id: "task-2", title: "Review PSM National Immunization Schedule", subtitle: "High-yield vaccine timetable & UIP guidelines", estimated_mins: 30, completed: true },
    { id: "task-3", title: "Attempt 1 Educational PACS Radiology IBQ Set", subtitle: "Chest X-rays & CT head trauma patterns", estimated_mins: 20, completed: false },
  ],
  overall_progress: {
    questions_solved: 1420,
    total_qbank: 3500,
    mock_tests_completed: 4,
    total_mocks: 12,
    subjects_completed: 11,
    total_subjects: 19,
    course_completion_pct: 42,
  },
  recent_activities: [
    { id: "act-1", title: "Pharmacology Mini-Test Attempted", meta: "Score: 42/50 (84%)", time: "2 hours ago", type: "qbank" },
    { id: "act-2", title: "Grand Mock Test #3 Evaluated", meta: "Score: 192/300 (PASSED)", time: "Yesterday", type: "mock" },
    { id: "act-3", title: "AI Clinical Case Simulator: Acute MI", meta: "Diagnostic Accuracy: 92%", time: "2 days ago", type: "case" },
  ],
  ai_recommendations: [
    { id: "rec-1", title: "Targeted Pharmacology QBank Sprint", reason: "Autonomic pharmacology accuracy dropped by 8% in last mock.", action_url: "/qbank" },
    { id: "rec-2", title: "Attempt Full NBE Mock Test #4", reason: "Maintain 150-minute exam stamina pacing before next weekend.", action_url: "/mocks" },
  ],
});

export default function DashboardPage() {
  const { user, profile } = useAuth();
  const [data, setData] = useState<OverviewData>(() => getInitialOverview(profile, user));
  const [tasks, setTasks] = useState<Array<{ id: string; title: string; subtitle: string; estimated_mins?: number; completed: boolean }>>(() => getInitialOverview(profile, user).daily_targets);

  useEffect(() => {
    // If auth profile loads, update student header info immediately
    setData((prev) => ({
      ...prev,
      student: {
        ...prev.student,
        name: profile?.full_name || user?.user_metadata?.full_name || prev.student.name,
        medical_college: profile?.medical_college || user?.user_metadata?.medical_college || prev.student.medical_college,
        country: profile?.country || user?.user_metadata?.country || prev.student.country,
        target_exam: profile?.target_exam || prev.student.target_exam,
      }
    }));

    fetchDashboardOverview()
      .then((resData) => {
        if (resData.success) {
          const realName = profile?.full_name || user?.user_metadata?.full_name || resData.student.name;
          const realCollege = profile?.medical_college || user?.user_metadata?.medical_college || resData.student.medical_college;
          const realCountry = profile?.country || user?.user_metadata?.country || resData.student.country;
          const realExam = profile?.target_exam || resData.student.target_exam;

          const merged: OverviewData = {
            ...resData,
            student: {
              ...resData.student,
              name: realName,
              medical_college: realCollege,
              country: realCountry,
              target_exam: realExam,
            }
          };

          setData(merged);
          setTasks(merged.daily_targets);
        }
      })
      .catch((err) => {
        console.warn("Dashboard overview backend fetch error (using local data):", err);
      });
  }, [user, profile]);

  const toggleTask = (id: string) => {
    const current = tasks.find((t) => t.id === id);
    const nextCompleted = !current?.completed;
    setTasks((prev) =>
      prev.map((t) => (t.id === id ? { ...t, completed: nextCompleted } : t))
    );
    toggleTaskComplete(id, nextCompleted).catch((e) => console.warn("Failed to update task state on backend:", e));
  };

  return (
    <SidebarLayout>
      <div className="space-y-8">
        
        {/* Welcome Card & Countdown */}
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
              <p className="text-xs text-slate-300 italic">{data.student.daily_motivation}</p>
            </div>

            <div className="p-4 rounded-2xl bg-white/10 backdrop-blur-md border border-white/15 text-center shrink-0 min-w-[160px]">
              <div className="text-3xl font-black text-teal-400">{data.student.days_until_exam}</div>
              <div className="text-[10px] font-extrabold uppercase tracking-wider text-slate-300 mt-1">
                Days Until Exam
              </div>
            </div>
          </div>
        </div>

        {/* AI Readiness Score & Progress Ribbon */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          
          {/* Left: AI Readiness Score Card */}
          <div className="lg:col-span-7 glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-teal-600 dark:text-teal-400" />
                <h3 className="font-extrabold text-base text-slate-900 dark:text-white">AI FMGE Readiness Score</h3>
              </div>
              <span className="text-xs font-bold text-emerald-600 bg-emerald-50 dark:bg-emerald-950 px-2.5 py-1 rounded-full border border-emerald-200">
                {data.readiness_score.trend}
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 items-center pt-2">
              <div className="p-4 rounded-xl bg-teal-50/80 dark:bg-teal-950/80 border border-teal-200 dark:border-teal-800 text-center space-y-1">
                <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">Estimated FMGE Marks</span>
                <div className="text-3xl font-black text-teal-700 dark:text-teal-300">{data.readiness_score.estimated_marks}</div>
                <div className="text-[11px] font-bold text-emerald-600 flex items-center justify-center gap-1">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>Above Cutoff (150 Marks)</span>
                </div>
              </div>

              <div className="space-y-2.5 text-xs font-semibold">
                <div>
                  <div className="flex justify-between mb-1">
                    <span>Subject Mastery</span>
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
                    <span>Time Management</span>
                    <span className="text-indigo-600">{data.readiness_score.time_management_pct}%</span>
                  </div>
                  <div className="w-full bg-slate-200 dark:bg-slate-800 rounded-full h-1.5">
                    <div className="bg-indigo-500 h-1.5 rounded-full" style={{ width: `${data.readiness_score.time_management_pct}%` }} />
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Right: Quick Stats & Progress */}
          <div className="lg:col-span-5 grid grid-cols-2 gap-4">
            <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
              <span className="text-[10px] font-bold text-slate-400 uppercase">Questions Solved</span>
              <div className="text-2xl font-black text-slate-900 dark:text-white">
                {data.overall_progress.questions_solved.toLocaleString()}
              </div>
              <span className="text-[11px] text-slate-500">out of 15,000 QBank</span>
            </div>

            <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
              <span className="text-[10px] font-bold text-slate-400 uppercase">300-Q Mocks</span>
              <div className="text-2xl font-black text-slate-900 dark:text-white">
                {data.overall_progress.mock_tests_completed} Tests
              </div>
              <span className="text-[11px] text-emerald-600 font-bold">Avg: 188 / 300</span>
            </div>

            <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
              <span className="text-[10px] font-bold text-slate-400 uppercase">Subjects Mastered</span>
              <div className="text-2xl font-black text-slate-900 dark:text-white">
                {data.overall_progress.subjects_completed} / 19
              </div>
              <span className="text-[11px] text-slate-500">7 Clinical, 5 Para</span>
            </div>

            <div className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-1">
              <span className="text-[10px] font-bold text-slate-400 uppercase">Course Progress</span>
              <div className="text-2xl font-black text-teal-600">
                {data.overall_progress.course_completion_pct}%
              </div>
              <span className="text-[11px] text-slate-500">On Track for Dec 2026</span>
            </div>
          </div>

        </div>

        {/* Daily Study Target Checklist & Quick Actions */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          
          {/* Daily Study Goal */}
          <div className="lg:col-span-7 glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="font-extrabold text-base text-slate-900 dark:text-white flex items-center gap-2">
                <Calendar className="w-5 h-5 text-teal-600" />
                <span>Today's Daily Target Checklist</span>
              </h3>
              <span className="text-xs text-slate-400 font-medium">Auto-generated by AI</span>
            </div>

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
                  <input
                    type="checkbox"
                    checked={task.completed}
                    onChange={() => {}}
                    className="mt-1 w-4 h-4 accent-teal-600 cursor-pointer"
                  />
                  <div className="flex-1">
                    <h4 className={`font-bold text-xs ${task.completed ? "line-through text-slate-500" : "text-slate-900 dark:text-white"}`}>
                      {task.title}
                    </h4>
                    <p className="text-[11px] text-slate-500 mt-0.5">{task.subtitle}</p>
                  </div>
                  <span className="text-[11px] font-bold text-slate-400">{task.estimated_mins} mins</span>
                </div>
              ))}
            </div>
          </div>

          {/* Quick Actions */}
          <div className="lg:col-span-5 space-y-3">
            <h3 className="font-extrabold text-base text-slate-900 dark:text-white">Quick Actions</h3>
            
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <Link
                href="/qbank"
                className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-teal-500 shadow-sm transition-all group space-y-1"
              >
                <div className="w-8 h-8 rounded-lg bg-teal-50 dark:bg-teal-950 text-teal-600 flex items-center justify-center font-bold">
                  <BookOpen className="w-4 h-4" />
                </div>
                <h4 className="font-bold text-xs text-slate-900 dark:text-white group-hover:text-teal-600">Solve QBank</h4>
                <p className="text-[10px] text-slate-500">15,000+ Clinical MCQs</p>
              </Link>

              <Link
                href="/mocks"
                className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-teal-500 shadow-sm transition-all group space-y-1"
              >
                <div className="w-8 h-8 rounded-lg bg-teal-50 dark:bg-teal-950 text-teal-600 flex items-center justify-center font-bold">
                  <Clock className="w-4 h-4" />
                </div>
                <h4 className="font-bold text-xs text-slate-900 dark:text-white group-hover:text-teal-600">300-Q CBT Mock</h4>
                <p className="text-[10px] text-slate-500">NBE Official Timed Session</p>
              </Link>

              <Link
                href="/ai-tutor"
                className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-teal-500 shadow-sm transition-all group space-y-1"
              >
                <div className="w-8 h-8 rounded-lg bg-teal-50 dark:bg-teal-950 text-teal-600 flex items-center justify-center font-bold">
                  <Bot className="w-4 h-4" />
                </div>
                <h4 className="font-bold text-xs text-slate-900 dark:text-white group-hover:text-teal-600">Ask AI Tutor</h4>
                <p className="text-[10px] text-slate-500">24/7 Clinical Doubt Solver</p>
              </Link>

              <Link
                href="/clinical-cases"
                className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-teal-500 shadow-sm transition-all group space-y-1"
              >
                <div className="w-8 h-8 rounded-lg bg-teal-50 dark:bg-teal-950 text-teal-600 flex items-center justify-center font-bold">
                  <Stethoscope className="w-4 h-4" />
                </div>
                <h4 className="font-bold text-xs text-slate-900 dark:text-white group-hover:text-teal-600">Clinical Cases</h4>
                <p className="text-[10px] text-slate-500">Patient Diagnostic Vignettes</p>
              </Link>
            </div>
          </div>

        </div>

      </div>
    </SidebarLayout>
  );
}
