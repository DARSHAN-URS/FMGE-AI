"use client";

import React, { useState } from "react";
import { Bot, Calendar, TrendingUp, Sparkles, Send, CheckCircle, RefreshCw, BarChart2, ShieldAlert } from "lucide-react";

export function AIShowcase() {
  const [activeTab, setActiveTab] = useState<"tutor" | "planner" | "analytics">("tutor");
  const [userQuery, setUserQuery] = useState("");
  const [chatMessages, setChatMessages] = useState([
    {
      sender: "ai",
      text: "Hello Doctor! I am your FMGE AI Clinical Tutor. Ask me any doubt on Indian NMC guidelines, pathology image diagnosis, or drug mechanisms."
    },
    {
      sender: "user",
      text: "What is the classic triad of Normal Pressure Hydrocephalus (NPH)?"
    },
    {
      sender: "ai",
      text: "The classic triad of NPH is remembered as 'Wet, Wacky, and Wobbly': 1. Urinary Incontinence (Wet), 2. Dementia (Wacky), 3. Gait Ataxia (Wobbly)."
    }
  ]);

  const handleSendQuery = (e: React.FormEvent) => {
    e.preventDefault();
    if (!userQuery.trim()) return;
    const newMsg = { sender: "user", text: userQuery };
    setChatMessages((prev) => [...prev, newMsg]);
    setUserQuery("");

    setTimeout(() => {
      setChatMessages((prev) => [
        ...prev,
        {
          sender: "ai",
          text: `Here is the high-yield FMGE breakdown for "${userQuery}": Focus on NBE previous years questions (PYQs) and clinical presentation features.`
        }
      ]);
    }, 600);
  };

  return (
    <section className="py-20 bg-slate-50 dark:bg-slate-950 border-t border-slate-200 dark:border-slate-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        
        {/* Header */}
        <div className="text-center max-w-3xl mx-auto space-y-4">
          <span className="text-xs font-bold uppercase tracking-wider text-teal-600 dark:text-teal-400 bg-teal-50 dark:bg-teal-950 px-3 py-1 rounded-full border border-teal-200 dark:border-teal-800">
            Powered by Healthcare AI Suite
          </span>
          <h2 className="text-3xl sm:text-4xl font-extrabold text-slate-900 dark:text-white">
            Experience Next-Gen <span className="gradient-text">Medical AI Intelligence</span>
          </h2>
          <p className="text-slate-600 dark:text-slate-300 text-base">
            Interact with our specialized AI tools designed to eliminate study gaps and guarantee peak NBE CBT exam performance.
          </p>

          {/* Nav Tabs */}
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
              <span>Pass Radar & Analytics</span>
            </button>
          </div>
        </div>

        {/* Tab 1: AI Tutor */}
        {activeTab === "tutor" && (
          <div className="mt-10 max-w-4xl mx-auto p-6 sm:p-7 rounded-3xl shadow-2xl bg-slate-900/95 border border-slate-800 backdrop-blur-xl text-white space-y-4">
            <div className="flex items-center justify-between pb-4 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <div className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse" />
                <span className="font-bold text-sm text-slate-100">FMGE AI Tutor • Active Session</span>
              </div>
              <span className="text-xs text-teal-300 font-bold bg-teal-950/90 px-3 py-1 rounded-full border border-teal-800">
                NMC Guideline Engine
              </span>
            </div>

            <div className="h-64 overflow-y-auto space-y-3 p-4 bg-slate-950/80 rounded-2xl border border-slate-800/80">
              {chatMessages.map((msg, idx) => (
                <div
                  key={idx}
                  className={`flex ${msg.sender === "user" ? "justify-end" : "justify-start"}`}
                >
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
            </div>

            <form onSubmit={handleSendQuery} className="mt-4 flex gap-2">
              <input
                type="text"
                value={userQuery}
                onChange={(e) => setUserQuery(e.target.value)}
                placeholder="Ask doubt about ECG, drug mechanism, PSM formula..."
                className="flex-1 px-4 py-2.5 rounded-xl border border-slate-750 bg-slate-950 text-xs text-slate-100 placeholder:text-slate-500 focus:outline-none focus:border-teal-400 focus:ring-1 focus:ring-teal-400 transition-colors"
              />
              <button
                type="submit"
                className="px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-500 text-white font-bold text-xs flex items-center gap-1.5 shadow-md shadow-teal-600/30 transition-all"
              >
                <span>Ask AI</span>
                <Send className="w-3.5 h-3.5" />
              </button>
            </form>
          </div>
        )}

        {/* Tab 2: AI Planner */}
        {activeTab === "planner" && (
          <div className="mt-10 max-w-4xl mx-auto p-6 sm:p-7 rounded-3xl shadow-2xl bg-slate-900/95 border border-slate-800 backdrop-blur-xl text-white space-y-6">
            <div className="flex items-center justify-between pb-4 border-b border-slate-800">
              <div>
                <h3 className="font-extrabold text-base text-white">Target Exam: FMGE December 2026</h3>
                <p className="text-xs text-slate-400 mt-0.5">142 Days Remaining • University: TSMU Tbilisi</p>
              </div>
              <span className="text-xs font-bold text-emerald-400 bg-emerald-950/80 px-3 py-1 rounded-full border border-emerald-800">
                Schedule On Track (100%)
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-4 rounded-2xl bg-slate-950/80 border border-slate-800">
                <span className="text-xs font-bold text-teal-400 uppercase tracking-wider">Today's Focus</span>
                <h4 className="font-bold text-white text-sm mt-1">Pharmacology High Yield</h4>
                <p className="text-xs text-slate-400 mt-1">Antimicrobials & Autonomic Drugs</p>
                <div className="mt-3 text-xs text-emerald-400 font-bold flex items-center gap-1">
                  <CheckCircle className="w-3.5 h-3.5" />
                  <span>35 MCQs Completed</span>
                </div>
              </div>

              <div className="p-4 rounded-2xl bg-slate-950/80 border border-slate-800">
                <span className="text-xs font-bold text-teal-400 uppercase tracking-wider">Evening Revision</span>
                <h4 className="font-bold text-white text-sm mt-1">PSM Biostatistics</h4>
                <p className="text-xs text-slate-400 mt-1">Sensitivity, Specificity & PPV</p>
                <div className="mt-3 text-xs text-amber-400 font-bold flex items-center gap-1">
                  <RefreshCw className="w-3.5 h-3.5" />
                  <span>Due in 2 Hours</span>
                </div>
              </div>

              <div className="p-4 rounded-2xl bg-slate-950/80 border border-slate-800">
                <span className="text-xs font-bold text-teal-400 uppercase tracking-wider">Upcoming Mock</span>
                <h4 className="font-bold text-white text-sm mt-1">NBE Part A Simulation</h4>
                <p className="text-xs text-slate-400 mt-1">150 Questions • Timed Mode</p>
                <div className="mt-3 text-xs text-teal-400 font-bold">Scheduled for Sunday</div>
              </div>
            </div>
          </div>
        )}

        {/* Tab 3: Analytics Radar */}
        {activeTab === "analytics" && (
          <div className="mt-10 max-w-4xl mx-auto p-6 sm:p-7 rounded-3xl shadow-2xl bg-slate-900/95 border border-slate-800 backdrop-blur-xl text-white grid grid-cols-1 md:grid-cols-2 gap-8">
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="font-extrabold text-base text-white">Estimated FMGE Pass Probability</h3>
                <span className="text-xl font-black text-emerald-400">86.2%</span>
              </div>
              <p className="text-xs text-slate-400 leading-relaxed">Based on your recent 4 Grand Test scores (Avg: 184/300, Cutoff: 150/300).</p>
              
              <div className="space-y-3 pt-2">
                <div>
                  <div className="flex justify-between text-xs font-bold mb-1">
                    <span className="text-slate-300">Clinical Subjects (Medicine, Surgery, OBG)</span>
                    <span className="text-emerald-400">82% Accuracy</span>
                  </div>
                  <div className="w-full bg-slate-800 rounded-full h-2">
                    <div className="bg-emerald-500 h-2 rounded-full w-[82%]" />
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-xs font-bold mb-1">
                    <span className="text-slate-300">Para-Clinical (Patho, Pharm, Micro)</span>
                    <span className="text-teal-400">76% Accuracy</span>
                  </div>
                  <div className="w-full bg-slate-800 rounded-full h-2">
                    <div className="bg-teal-500 h-2 rounded-full w-[76%]" />
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-xs font-bold mb-1">
                    <span className="text-slate-300">Pre-Clinical (Anatomy, Physio, Biochem)</span>
                    <span className="text-cyan-400">71% Accuracy</span>
                  </div>
                  <div className="w-full bg-slate-800 rounded-full h-2">
                    <div className="bg-cyan-500 h-2 rounded-full w-[71%]" />
                  </div>
                </div>
              </div>
            </div>

            <div className="p-5 rounded-2xl bg-slate-950/80 border border-slate-800 flex flex-col justify-between">
              <div className="space-y-2">
                <div className="flex items-center gap-2 text-rose-400 font-bold text-xs uppercase tracking-wider">
                  <ShieldAlert className="w-4 h-4" />
                  <span>AI Flagged Weak Spots</span>
                </div>
                <h4 className="font-extrabold text-sm text-white">Forensic Medicine IPC Sections</h4>
                <p className="text-xs text-slate-400 leading-relaxed">
                  Foreign medical curricula rarely emphasize Indian legal medicine (inquests, dying declarations, Sec 304A). High priority for next 7 days.
                </p>
              </div>

              <div className="mt-4 pt-3 border-t border-slate-800 flex items-center justify-between">
                <span className="text-xs text-slate-400 font-medium">Recommended Action:</span>
                <span className="text-xs text-teal-300 font-bold">Solve 20 FMT MCQs &rarr;</span>
              </div>
            </div>
          </div>
        )}

      </div>
    </section>
  );
}
