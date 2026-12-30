"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, Send, Sparkles, CheckCircle2, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

function ClinicalSimulatorContent() {
  const searchParams = useSearchParams();
  const caseId = searchParams.get("case_id") || "c-101";

  const [sessionId, setSessionId] = useState<string | null>(null);
  const [caseInfo, setCaseInfo] = useState<any>(null);
  const [activeTab, setActiveTab] = useState<"history" | "exam" | "labs" | "diagnosis">("history");

  const [chatMessages, setChatMessages] = useState<Array<{ sender: string; text: string }>>([]);
  const [chatInput, setChatInput] = useState("");
  const [sendingChat, setSendingChat] = useState(false);

  const [examFindings, setExamFindings] = useState<Record<string, string>>({});
  const [labReports, setLabReports] = useState<Record<string, any>>({});

  const [primaryDiag, setPrimaryDiag] = useState("");
  const [treatmentPlan, setTreatmentPlan] = useState("");
  const [evaluation, setEvaluation] = useState<any>(null);
  const [evaluating, setEvaluating] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/clinical-cases/start", {
      method: "POST",
      body: JSON.stringify({ case_id: caseId }),
    })
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to start clinical simulation.");
        setSessionId(data.session_id);
        setCaseInfo(data.case);
        setChatMessages(data.chat_history || []);
      })
      .catch((err) => setError(err?.message || "Failed to initialize patient EMR."))
      .finally(() => setLoading(false));
  }, [caseId]);

  const handleSendChat = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!sessionId || !chatInput.trim() || sendingChat) return;
    const msg = chatInput.trim();
    setChatInput("");
    setSendingChat(true);
    setError(null);
    try {
      const res = await authenticatedFetch(`/api/fmge/clinical-cases/${encodeURIComponent(sessionId)}/chat`, {
        method: "POST",
        body: JSON.stringify({ message: msg }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Virtual patient failed to reply.");
      setChatMessages(data.chat_history || []);
    } catch (err: any) {
      setError(err?.message || "Patient response failed.");
    } finally {
      setSendingChat(false);
    }
  };

  const handleExamineSystem = async (sys: string) => {
    if (!sessionId) return;
    setError(null);
    try {
      const res = await authenticatedFetch(`/api/fmge/clinical-cases/${encodeURIComponent(sessionId)}/examine`, {
        method: "POST",
        body: JSON.stringify({ system: sys }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Examination query failed.");
      setExamFindings((prev) => ({ ...prev, [sys]: data.findings }));
    } catch (err: any) {
      setError(err?.message || "Physical exam failed.");
    }
  };

  const handleOrderLab = async (testName: string) => {
    if (!sessionId) return;
    setError(null);
    try {
      const res = await authenticatedFetch(`/api/fmge/clinical-cases/${encodeURIComponent(sessionId)}/investigations`, {
        method: "POST",
        body: JSON.stringify({ tests: [testName] }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Lab order failed.");
      setLabReports((prev) => ({ ...prev, ...(data.reports || {}) }));
    } catch (err: any) {
      setError(err?.message || "Investigation order failed.");
    }
  };

  const handleEvaluate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!sessionId || !primaryDiag.trim() || !treatmentPlan.trim()) return;
    setEvaluating(true);
    setError(null);
    try {
      const res = await authenticatedFetch(`/api/fmge/clinical-cases/${encodeURIComponent(sessionId)}/evaluate`, {
        method: "POST",
        body: JSON.stringify({
          primary_diagnosis: primaryDiag.trim(),
          treatment_plan: treatmentPlan.trim(),
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "AI case evaluation failed.");
      setEvaluation(data);
    } catch (err: any) {
      setError(err?.message || "Evaluation failed.");
    } finally {
      setEvaluating(false);
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-6 max-w-6xl">
        <Link href="/clinical-cases" className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 hover:text-teal-600">
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Clinical Cases Hub</span>
        </Link>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading || !caseInfo ? (
          <div className="text-xs text-slate-500">{loading ? "Loading Virtual Patient EMR..." : "Case unavailable."}</div>
        ) : (
          <>
            <div className="glass-panel p-6 rounded-2xl border border-teal-200 dark:border-slate-800 space-y-2">
              <span className="text-[10px] font-bold uppercase text-teal-600 bg-teal-50 dark:bg-teal-950 px-2.5 py-0.5 rounded">
                {caseInfo.subject} • {caseInfo.organ_system}
              </span>
              <h1 className="text-xl font-extrabold text-slate-900 dark:text-white">{caseInfo.title}</h1>
              <p className="text-xs text-slate-500">{caseInfo.chief_complaint}</p>
            </div>

            <div className="flex gap-2 border-b border-slate-200 dark:border-slate-800 pb-3">
              {[
                { id: "history", label: "Patient Interview" },
                { id: "exam", label: "Physical Exam" },
                { id: "labs", label: "Investigations" },
                { id: "diagnosis", label: "Submit Diagnosis" },
              ].map((t) => (
                <button
                  key={t.id}
                  onClick={() => setActiveTab(t.id as any)}
                  className={`px-4 py-2 rounded-xl text-xs font-bold ${
                    activeTab === t.id ? "bg-teal-600 text-white" : "bg-white dark:bg-slate-900 border border-slate-200"
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>

            {activeTab === "history" && (
              <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
                <div className="space-y-3 max-h-80 overflow-y-auto p-2">
                  {chatMessages.map((m, i) => (
                    <div key={i} className={`flex ${m.sender === "doctor" ? "justify-end" : "justify-start"}`}>
                      <div
                        className={`p-3.5 rounded-2xl max-w-[85%] text-xs ${
                          m.sender === "doctor" ? "bg-teal-600 text-white" : "bg-slate-100 dark:bg-slate-800"
                        }`}
                      >
                        {m.text}
                      </div>
                    </div>
                  ))}
                </div>

                <form onSubmit={handleSendChat} className="flex gap-2 pt-2 border-t border-slate-200 dark:border-slate-800">
                  <input
                    type="text"
                    value={chatInput}
                    onChange={(e) => setChatInput(e.target.value)}
                    placeholder="Ask patient about symptoms, onset, past history..."
                    className="flex-1 px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs"
                  />
                  <button
                    type="submit"
                    disabled={sendingChat}
                    className="px-4 py-2.5 rounded-xl bg-teal-600 text-white text-xs font-bold flex items-center gap-1"
                  >
                    <Send className="w-3.5 h-3.5" />
                    <span>{sendingChat ? "..." : "Ask"}</span>
                  </button>
                </form>
              </div>
            )}

            {activeTab === "exam" && (
              <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4 text-xs">
                <div className="flex flex-wrap gap-2">
                  {(caseInfo.available_systems || ["General", "CVS", "RS", "CNS"]).map((sys: string) => (
                    <button
                      key={sys}
                      onClick={() => handleExamineSystem(sys)}
                      className="px-3.5 py-2 rounded-xl bg-slate-900 text-white font-bold"
                    >
                      Examine {sys}
                    </button>
                  ))}
                </div>
                {Object.entries(examFindings).map(([sys, text]) => (
                  <div key={sys} className="p-4 rounded-xl bg-slate-950 text-slate-200 font-mono space-y-1">
                    <div className="text-teal-400 font-bold">{sys} Examination</div>
                    <p>{text}</p>
                  </div>
                ))}
              </div>
            )}

            {activeTab === "labs" && (
              <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4 text-xs">
                <div className="flex flex-wrap gap-2">
                  {(caseInfo.available_investigations || ["ECG", "CBC", "Troponin"]).map((test: string) => (
                    <button
                      key={test}
                      onClick={() => handleOrderLab(test)}
                      className="px-3.5 py-2 rounded-xl bg-teal-600 text-white font-bold"
                    >
                      Order {test}
                    </button>
                  ))}
                </div>
                {Object.entries(labReports).map(([name, val]) => (
                  <div key={name} className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                    <div className="font-bold">{name}</div>
                    <pre className="text-xs text-slate-600 dark:text-slate-300 whitespace-pre-wrap mt-1">
                      {typeof val === "string" ? val : JSON.stringify(val, null, 2)}
                    </pre>
                  </div>
                ))}
              </div>
            )}

            {activeTab === "diagnosis" && (
              <form onSubmit={handleEvaluate} className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4 text-xs">
                <div>
                  <label className="block font-bold mb-1">Primary Diagnosis</label>
                  <input
                    type="text"
                    required
                    value={primaryDiag}
                    onChange={(e) => setPrimaryDiag(e.target.value)}
                    placeholder="Enter primary diagnosis..."
                    className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                  />
                </div>
                <div>
                  <label className="block font-bold mb-1">Treatment &amp; Management Plan</label>
                  <textarea
                    rows={4}
                    required
                    value={treatmentPlan}
                    onChange={(e) => setTreatmentPlan(e.target.value)}
                    placeholder="Outline immediate interventions and definitive therapy..."
                    className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                  />
                </div>
                <button
                  type="submit"
                  disabled={evaluating}
                  className="px-6 py-3 rounded-xl bg-teal-600 hover:bg-teal-700 text-white font-bold flex items-center gap-1.5"
                >
                  <Sparkles className="w-4 h-4" />
                  <span>{evaluating ? "Evaluating Clinical Reasoning..." : "Submit for AI Examiner Score"}</span>
                </button>

                {evaluation && (
                  <div className="p-5 rounded-2xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 space-y-2">
                    <div className="font-extrabold text-emerald-700 dark:text-emerald-300 flex items-center gap-1.5">
                      <CheckCircle2 className="w-4 h-4" />
                      <span>Score: {evaluation.overall_score}% • Reference Diagnosis: {evaluation.correct_diagnosis}</span>
                    </div>
                    <p className="text-slate-700 dark:text-slate-300">{evaluation.evaluation?.feedback}</p>
                  </div>
                )}
              </form>
            )}
          </>
        )}
      </div>
    </SidebarLayout>
  );
}

export default function ClinicalCaseSimulatorPage() {
  return (
    <Suspense fallback={<div className="p-8 text-xs text-slate-500">Loading Simulator...</div>}>
      <ClinicalSimulatorContent />
    </Suspense>
  );
}
