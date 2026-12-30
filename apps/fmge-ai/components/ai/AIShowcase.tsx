"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Bot, Calendar, TrendingUp, Send, CheckCircle, ShieldAlert, ArrowRight } from "lucide-react";
import { sendTutorMessage } from "@/services/fmge_tutor";
import { useAuth } from "@/components/common/AuthContext";

export function AIShowcase() {
  const { user, isAuthenticated } = useAuth();
  const [activeTab, setActiveTab] = useState<"tutor" | "planner" | "analytics">("tutor");
  const [userQuery, setUserQuery] = useState("");
  const [loadingReply, setLoadingReply] = useState(false);
  const [tutorError, setTutorError] = useState<string | null>(null);
  const [chatMessages, setChatMessages] = useState<Array<{ sender: string; text: string }>>([
    {
      sender: "ai",
      text: "Hello Doctor! Ask a medical question to test the live FMGE AI Medical Tutor (requires an active signed-in account).",
    },
  ]);

  const handleSendQuery = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!userQuery.trim() || loadingReply) return;

    const queryText = userQuery.trim();
    setUserQuery("");
    setTutorError(null);
    setChatMessages((prev) => [...prev, { sender: "user", text: queryText }]);

    if (!isAuthenticated) {
      setTutorError("Please sign in to receive live AI responses from the medical tutor engine.");
      return;
    }

    setLoadingReply(true);
    try {
      const res = await sendTutorMessage({
        user_id: user?.id || "",
        message: queryText,
        mode: "Professor Mode",
      });
      setChatMessages((prev) => [...prev, { sender: "ai", text: res.reply }]);
    } catch (err: any) {
      setTutorError(err?.message || "Live AI tutor request failed.");
    } finally {
      setLoadingReply(false);
    }
  };

  return (
    <section className="py-20 bg-slate-50 dark:bg-slate-950 border-t border-slate-200 dark:border-slate-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-3xl mx-auto space-y-4">
          <span className="text-xs font-bold uppercase tracking-wider text-teal-600 dark:text-teal-400 bg-teal-50 dark:bg-teal-950 px-3 py-1 rounded-full border border-teal-200 dark:border-teal-800">
            Powered by Healthcare AI Suite
          </span>
          <h2 className="text-3xl sm:text-4xl font-extrabold text-slate-900 dark:text-white">
            Core FMGE Preparation <span className="gradient-text">AI Modules</span>
          </h2>
          <p className="text-slate-600 dark:text-slate-300 text-base">
            Every study module is persisted to your student database and backed by live AI reasoning.
          </p>

          <div className="flex justify-center gap-3 pt-6">
            <button
              onClick={() => setActiveTab("tutor")}
              className={`flex items-center gap-2 px-5 py-2.5 rounded-xl text-xs font-bold transition-all ${
                activeTab === "tutor"
                  ? "bg-teal-600 text-white shadow-lg shadow-teal-600/30"
                  : "bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-100"
              }`}
            >
              <Bot className="w-4 h-4" />
              <span>AI Clinical Tutor</span>
            </button>

            <button
              onClick={() => setActiveTab("planner")}
              className={`flex items-center gap-2 px-5 py-2.5 rounded-xl text-xs font-bold transition-all ${
                activeTab === "planner"
                  ? "bg-teal-600 text-white shadow-lg shadow-teal-600/30"
                  : "bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-100"
              }`}
            >
              <Calendar className="w-4 h-4" />
              <span>AI Study Planner</span>
            </button>

            <button
              onClick={() => setActiveTab("analytics")}
              className={`flex items-center gap-2 px-5 py-2.5 rounded-xl text-xs font-bold transition-all ${
                activeTab === "analytics"
                  ? "bg-teal-600 text-white shadow-lg shadow-teal-600/30"
                  : "bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-100"
              }`}
            >
              <TrendingUp className="w-4 h-4" />
              <span>Pass Radar &amp; Analytics</span>
            </button>
          </div>
        </div>

        {activeTab === "tutor" && (
          <div className="mt-10 max-w-4xl mx-auto p-6 sm:p-7 rounded-3xl shadow-2xl bg-slate-900/95 border border-slate-800 backdrop-blur-xl text-white space-y-4">
            <div className="flex items-center justify-between pb-4 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <div className="w-2.5 h-2.5 rounded-full bg-emerald-400" />
                <span className="font-bold text-sm text-slate-100">FMGE AI Medical Tutor</span>
              </div>
              <Link href="/ai-tutor" className="text-xs text-teal-300 font-bold hover:underline">
                Open Full Tutor Workspace &rarr;
              </Link>
            </div>

            <div className="h-60 overflow-y-auto space-y-3 p-4 bg-slate-950/80 rounded-2xl border border-slate-800/80">
              {chatMessages.map((msg, idx) => (
                <div key={idx} className={`flex ${msg.sender === "user" ? "justify-end" : "justify-start"}`}>
                  <div
                    className={`max-w-xl p-3.5 rounded-2xl text-xs leading-relaxed ${
                      msg.sender === "user"
                        ? "bg-teal-600 text-white font-medium shadow-md"
                        : "bg-slate-850 text-slate-100 border border-slate-750"
                    }`}
                  >
                    {msg.text}
                  </div>
                </div>
              ))}
              {loadingReply && <div className="text-xs text-teal-400">Synthesizing textbook explanation...</div>}
            </div>

            {tutorError && (
              <div className="p-3 rounded-xl bg-amber-950/70 border border-amber-800 text-amber-200 text-xs flex items-center justify-between gap-3">
                <span>{tutorError}</span>
                {!isAuthenticated && (
                  <Link href="/login" className="px-3 py-1 rounded-lg bg-teal-600 text-white font-bold shrink-0">
                    Sign In
                  </Link>
                )}
              </div>
            )}

            <form onSubmit={handleSendQuery} className="mt-4 flex gap-2">
              <input
                type="text"
                value={userQuery}
                onChange={(e) => setUserQuery(e.target.value)}
                placeholder="Ask doubt about ECG, drug mechanism, PSM formula..."
                className="flex-1 px-4 py-2.5 rounded-xl border border-slate-750 bg-slate-950 text-xs text-slate-100 placeholder:text-slate-500 focus:outline-none focus:border-teal-400"
              />
              <button
                type="submit"
                disabled={loadingReply}
                className="px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-500 disabled:opacity-50 text-white font-bold text-xs flex items-center gap-1.5"
              >
                <span>{loadingReply ? "Thinking..." : "Ask AI"}</span>
                <Send className="w-3.5 h-3.5" />
              </button>
            </form>
          </div>
        )}

        {activeTab === "planner" && (
          <div className="mt-10 max-w-4xl mx-auto p-6 sm:p-7 rounded-3xl shadow-2xl bg-slate-900/95 border border-slate-800 text-white space-y-6">
            <div className="flex items-center justify-between pb-4 border-b border-slate-800">
              <div>
                <h3 className="font-extrabold text-base text-white">Adaptive 19-Subject Roadmap Engine</h3>
                <p className="text-xs text-slate-400 mt-0.5">Builds daily checklists aligned to your weak subjects and target exam date</p>
              </div>
              <Link href="/planner" className="px-4 py-2 rounded-xl bg-teal-600 text-white text-xs font-bold flex items-center gap-1.5">
                <span>Configure Your Plan</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
              <div className="p-4 rounded-2xl bg-slate-950/80 border border-slate-800 space-y-2">
                <CheckCircle className="w-4 h-4 text-teal-400" />
                <h4 className="font-bold text-white">Diagnostic Calibration</h4>
                <p className="text-slate-400">Identifies weak areas from your QBank and mock accuracy before assigning daily blocks.</p>
              </div>
              <div className="p-4 rounded-2xl bg-slate-950/80 border border-slate-800 space-y-2">
                <CheckCircle className="w-4 h-4 text-teal-400" />
                <h4 className="font-bold text-white">Spaced Repetition Queue</h4>
                <p className="text-slate-400">Automatically resurfaces missed QBank concepts for targeted revision.</p>
              </div>
              <div className="p-4 rounded-2xl bg-slate-950/80 border border-slate-800 space-y-2">
                <CheckCircle className="w-4 h-4 text-teal-400" />
                <h4 className="font-bold text-white">Live Calendar Rescheduling</h4>
                <p className="text-slate-400">Track task completion and reschedule study blocks directly against your account.</p>
              </div>
            </div>
          </div>
        )}

        {activeTab === "analytics" && (
          <div className="mt-10 max-w-4xl mx-auto p-6 sm:p-7 rounded-3xl shadow-2xl bg-slate-900/95 border border-slate-800 text-white grid grid-cols-1 md:grid-cols-2 gap-8">
            <div className="space-y-3">
              <h3 className="font-extrabold text-base text-white">NBE Cutoff &amp; Subject Matrix</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Tracks your persisted QBank attempts, CBT Grand Test pacing, and clinical simulation scores against the 150/300 NBE qualifying mark.
              </p>
              <Link href="/analytics" className="inline-flex items-center gap-1.5 text-xs font-bold text-teal-400 hover:underline">
                <span>View Analytics Dashboard</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>

            <div className="p-5 rounded-2xl bg-slate-950/80 border border-slate-800 space-y-2">
              <div className="flex items-center gap-2 text-amber-400 font-bold text-xs uppercase tracking-wider">
                <ShieldAlert className="w-4 h-4" />
                <span>Curriculum Gap Detection</span>
              </div>
              <h4 className="font-extrabold text-sm text-white">Country Syllabus Comparison</h4>
              <p className="text-xs text-slate-400 leading-relaxed">
                Pinpoints high-weightage Indian NBE topics such as Forensic Medicine and Community Medicine relative to your accuracy matrix.
              </p>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
