"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { CheckCircle2, ArrowRight, ArrowLeft, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

const ALL_SUBJECTS = [
  "Anatomy", "Physiology", "Biochemistry", "Pathology", "Microbiology",
  "Pharmacology", "Forensic Medicine", "Community Medicine",
  "General Medicine", "General Surgery", "Obstetrics & Gynecology",
  "Pediatrics", "Orthopedics", "Ophthalmology", "ENT", "Dermatology",
  "Psychiatry", "Radiology", "Anesthesia"
];

interface DiagnosticQuestion {
  id: number;
  subject: string;
  question_stem: string;
  options: string[];
}

export default function OnboardingPage() {
  const router = useRouter();
  const [step, setStep] = useState(1);

  const [targetExam, setTargetExam] = useState("FMGE Dec 2026");
  const [medicalCollege, setMedicalCollege] = useState("");
  const [country, setCountry] = useState("");
  const [studyStatus, setStudyStatus] = useState("Intermediate");
  const [dailyHours, setDailyHours] = useState("2-4 Hours");
  const [studyMode, setStudyMode] = useState("AI Tutor & QBank");
  const [weakSubjects, setWeakSubjects] = useState<string[]>([]);
  const [strongSubjects, setStrongSubjects] = useState<string[]>([]);

  const [diagnosticQuestions, setDiagnosticQuestions] = useState<DiagnosticQuestion[]>([]);
  const [diagnosticAnswers, setDiagnosticAnswers] = useState<Record<number, number>>({});
  const [diagnosticResult, setDiagnosticResult] = useState<{
    score: number;
    total: number;
    accuracy_pct: number;
    recommended_plan: string;
  } | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/auth/diagnostic-questions?limit=5")
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`HTTP ${res.status}`))))
      .then((data) => {
        if (data.success && Array.isArray(data.questions)) {
          setDiagnosticQuestions(data.questions);
        }
      })
      .catch((err) => setError(err?.message || "Could not load diagnostic assessment questions."));
  }, []);

  const toggleItem = (list: string[], setList: React.Dispatch<React.SetStateAction<string[]>>, sub: string) => {
    setList(list.includes(sub) ? list.filter((s) => s !== sub) : [...list, sub]);
  };

  const handleSubmitDiagnostic = async () => {
    if (Object.keys(diagnosticAnswers).length === 0) {
      setError("Please select answers for the diagnostic questions first.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/auth/submit-diagnostic", {
        method: "POST",
        body: JSON.stringify({ answers: diagnosticAnswers }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Diagnostic grading failed.");
      setDiagnosticResult({
        score: data.score,
        total: data.total,
        accuracy_pct: data.accuracy_pct,
        recommended_plan: data.recommended_plan,
      });
    } catch (err: any) {
      setError(err?.message || "Failed to grade diagnostic quiz.");
    } finally {
      setSaving(false);
    }
  };

  const handleFinishOnboarding = async () => {
    setSaving(true);
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/auth/onboarding", {
        method: "POST",
        body: JSON.stringify({
          target_exam: targetExam,
          medical_college: medicalCollege.trim() || null,
          country_of_study: country.trim() || null,
          study_status: studyStatus,
          daily_study_hours: dailyHours,
          preferred_study_mode: studyMode,
          weak_subjects: weakSubjects,
          strong_subjects: strongSubjects,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to save onboarding preferences.");
      router.push("/dashboard");
    } catch (err: any) {
      setError(err?.message || "Failed to save onboarding profile.");
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen pt-28 pb-20 max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
      <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="w-8 h-8 rounded-full bg-teal-600 text-white font-bold text-xs flex items-center justify-center">
              {step}
            </span>
            <span className="font-extrabold text-sm text-slate-900 dark:text-white">
              {step === 1 && "Step 1: Exam & Medical College"}
              {step === 2 && "Step 2: Study Habits & Schedule"}
              {step === 3 && "Step 3: Weak & Strong Subjects"}
              {step === 4 && "Step 4: Live Baseline Diagnostic Assessment"}
            </span>
          </div>
          <span className="text-xs font-bold text-teal-600 dark:text-teal-400">Step {step} of 4</span>
        </div>

        <div className="w-full bg-slate-200 dark:bg-slate-800 rounded-full h-2">
          <div className="bg-teal-600 h-2 rounded-full transition-all duration-500" style={{ width: `${step * 25}%` }} />
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="glass-panel p-8 rounded-3xl border border-slate-200 dark:border-slate-800 space-y-6">
        {step === 1 && (
          <div className="space-y-4 text-xs">
            <div>
              <label className="block font-bold mb-1">Target Examination</label>
              <select
                value={targetExam}
                onChange={(e) => setTargetExam(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
              >
                <option value="FMGE Dec 2026">FMGE Dec 2026</option>
                <option value="FMGE June 2027">FMGE June 2027</option>
                <option value="NMC NExT Step 1">NMC NExT Step 1</option>
              </select>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block font-bold mb-1">Medical College / University</label>
                <input
                  type="text"
                  value={medicalCollege}
                  onChange={(e) => setMedicalCollege(e.target.value)}
                  placeholder="Enter your university name"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
              </div>
              <div>
                <label className="block font-bold mb-1">Country of Graduation</label>
                <input
                  type="text"
                  value={country}
                  onChange={(e) => setCountry(e.target.value)}
                  placeholder="e.g. Georgia, Russia, Philippines"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
              </div>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-4 text-xs">
            <div>
              <label className="block font-bold mb-1">Current Preparation Stage</label>
              <select
                value={studyStatus}
                onChange={(e) => setStudyStatus(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
              >
                <option value="Beginner">First-Time Foundation</option>
                <option value="Intermediate">Active Revision Phase</option>
                <option value="Repeat Attempt">Repeater High-Yield Sprint</option>
              </select>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block font-bold mb-1">Daily Study Hours</label>
                <select
                  value={dailyHours}
                  onChange={(e) => setDailyHours(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                >
                  <option value="2-4 Hours">2-4 Hours</option>
                  <option value="4-6 Hours">4-6 Hours</option>
                  <option value="6-8 Hours">6-8 Hours</option>
                  <option value="8+ Hours">8+ Hours</option>
                </select>
              </div>
              <div>
                <label className="block font-bold mb-1">Preferred Study Mode</label>
                <select
                  value={studyMode}
                  onChange={(e) => setStudyMode(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                >
                  <option value="AI Tutor & QBank">AI Tutor &amp; QBank</option>
                  <option value="Mock Tests First">Mock Tests First</option>
                  <option value="Clinical Case Practice">Clinical Case Practice</option>
                </select>
              </div>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="space-y-6 text-xs">
            <div>
              <h3 className="font-bold text-sm mb-2">Priority Weak Subjects</h3>
              <div className="flex flex-wrap gap-2">
                {ALL_SUBJECTS.map((sub) => (
                  <button
                    key={sub}
                    type="button"
                    onClick={() => toggleItem(weakSubjects, setWeakSubjects, sub)}
                    className={`px-3 py-1.5 rounded-xl font-bold border ${
                      weakSubjects.includes(sub)
                        ? "bg-rose-600 text-white border-rose-600"
                        : "bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700"
                    }`}
                  >
                    {sub}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <h3 className="font-bold text-sm mb-2">Strong Subjects</h3>
              <div className="flex flex-wrap gap-2">
                {ALL_SUBJECTS.map((sub) => (
                  <button
                    key={sub}
                    type="button"
                    onClick={() => toggleItem(strongSubjects, setStrongSubjects, sub)}
                    className={`px-3 py-1.5 rounded-xl font-bold border ${
                      strongSubjects.includes(sub)
                        ? "bg-teal-600 text-white border-teal-600"
                        : "bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700"
                    }`}
                  >
                    {sub}
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {step === 4 && (
          <div className="space-y-5">
            {diagnosticQuestions.length === 0 ? (
              <div className="text-xs text-slate-500">Loading database diagnostic items...</div>
            ) : (
              diagnosticQuestions.map((q, idx) => (
                <div key={q.id} className="p-4 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-3">
                  <div className="text-xs font-bold text-teal-600">
                    Q{idx + 1} • {q.subject}
                  </div>
                  <p className="text-xs font-semibold text-slate-900 dark:text-white">{q.question_stem}</p>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {(q.options || []).map((opt: any, optIdx: number) => {
                      const optVal = typeof opt === "object" && opt !== null ? opt.id : optIdx;
                      const optLabel = typeof opt === "object" && opt !== null ? opt.text : opt;
                      return (
                        <button
                          key={optVal}
                          type="button"
                          onClick={() => setDiagnosticAnswers((prev) => ({ ...prev, [q.id]: optVal }))}
                          className={`text-left px-3 py-2 rounded-xl text-xs border ${
                            diagnosticAnswers[q.id] === optVal
                              ? "bg-teal-600 text-white border-teal-600"
                              : "bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700"
                          }`}
                        >
                          {optLabel}
                        </button>
                      );
                    })}
                  </div>
                </div>
              ))
            )}

            {diagnosticQuestions.length > 0 && !diagnosticResult && (
              <button
                type="button"
                disabled={saving}
                onClick={handleSubmitDiagnostic}
                className="px-5 py-2.5 rounded-xl bg-slate-900 text-white text-xs font-bold"
              >
                {saving ? "Evaluating..." : "Submit Diagnostic Quiz"}
              </button>
            )}

            {diagnosticResult && (
              <div className="p-4 rounded-2xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-xs space-y-1">
                <div className="font-extrabold text-emerald-700 dark:text-emerald-300 flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4" />
                  <span>
                    Baseline Score: {diagnosticResult.score} / {diagnosticResult.total} ({diagnosticResult.accuracy_pct}%)
                  </span>
                </div>
                <div className="text-slate-600 dark:text-slate-300">
                  Recommended Plan: <strong>{diagnosticResult.recommended_plan}</strong>
                </div>
              </div>
            )}
          </div>
        )}

        <div className="flex items-center justify-between pt-4 border-t border-slate-200 dark:border-slate-800">
          <button
            type="button"
            disabled={step === 1}
            onClick={() => setStep((s) => Math.max(1, s - 1))}
            className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold disabled:opacity-40 flex items-center gap-1"
          >
            <ArrowLeft className="w-4 h-4" />
            <span>Back</span>
          </button>

          {step < 4 ? (
            <button
              type="button"
              onClick={() => setStep((s) => Math.min(4, s + 1))}
              className="px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-bold flex items-center gap-1.5"
            >
              <span>Next Step</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          ) : (
            <button
              type="button"
              disabled={saving}
              onClick={handleFinishOnboarding}
              className="px-6 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white text-xs font-bold flex items-center gap-1.5"
            >
              <span>{saving ? "Saving..." : "Save & Enter Workspace"}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
