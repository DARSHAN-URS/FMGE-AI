"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { Play, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

const AVAILABLE_SUBJECTS = [
  "General Medicine", "General Surgery", "Obstetrics & Gynecology",
  "Pharmacology", "Pathology", "Community Medicine",
  "Anatomy", "Physiology", "Biochemistry", "Microbiology",
  "Forensic Medicine", "Pediatrics", "Orthopedics", "Ophthalmology",
  "ENT", "Dermatology", "Psychiatry", "Radiology", "Anesthesia"
];

export default function CustomTestBuilderPage() {
  const router = useRouter();
  const [testTitle, setTestTitle] = useState("My Custom FMGE Practice Test");
  const [selectedSubjects, setSelectedSubjects] = useState<string[]>(["General Medicine", "Pharmacology"]);
  const [questionCount, setQuestionCount] = useState(30);
  const [durationMins, setDurationMins] = useState(30);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const toggleSubject = (sub: string) => {
    setSelectedSubjects((prev) =>
      prev.includes(sub) ? prev.filter((s) => s !== sub) : [...prev, sub]
    );
  };

  const handleLaunchTest = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/mock-tests/create", {
        method: "POST",
        body: JSON.stringify({
          title: testTitle.trim() || "Custom NBE CBT Practice Mock",
          subjects: selectedSubjects,
          total_questions: questionCount,
          duration_mins: durationMins,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Could not create mock session.");
      router.push(`/mocks/simulation?test_id=${encodeURIComponent(data.session_id)}`);
    } catch (err: any) {
      setError(err?.message || "Failed to generate mock session.");
      setCreating(false);
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-4xl">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-teal-600 dark:text-teal-400 bg-teal-50 dark:bg-teal-950 px-3 py-1 rounded-full border border-teal-200">
            Interactive Test Generator
          </span>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white mt-2">Custom Test Builder</h1>
          <p className="text-xs text-slate-500">
            Create a persisted CBT test session from your chosen subjects and question count.
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleLaunchTest} className="glass-panel p-8 rounded-3xl border border-slate-200 dark:border-slate-800 space-y-6">
          <div>
            <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">Test Title</label>
            <input
              type="text"
              required
              value={testTitle}
              onChange={(e) => setTestTitle(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-2">Max Question Count</label>
              <div className="grid grid-cols-4 gap-2">
                {[10, 30, 60, 150].map((num) => (
                  <button
                    key={num}
                    type="button"
                    onClick={() => {
                      setQuestionCount(num);
                      setDurationMins(num);
                    }}
                    className={`py-2 rounded-xl text-xs font-bold border ${
                      questionCount === num
                        ? "bg-teal-600 text-white border-teal-600"
                        : "bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800"
                    }`}
                  >
                    {num} Qs
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-2">Duration (Minutes)</label>
              <input
                type="number"
                min={5}
                max={300}
                value={durationMins}
                onChange={(e) => setDurationMins(Number(e.target.value) || 30)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-2">Filter Subjects (leave empty for all)</label>
            <div className="flex flex-wrap gap-2">
              {AVAILABLE_SUBJECTS.map((sub) => (
                <button
                  key={sub}
                  type="button"
                  onClick={() => toggleSubject(sub)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-bold border ${
                    selectedSubjects.includes(sub)
                      ? "bg-teal-600 text-white border-teal-600"
                      : "bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700"
                  }`}
                >
                  {sub}
                </button>
              ))}
            </div>
          </div>

          <button
            type="submit"
            disabled={creating}
            className="px-6 py-3 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white font-bold text-xs flex items-center gap-2"
          >
            <Play className="w-4 h-4" />
            <span>{creating ? "Building Mock Session..." : "Create & Launch CBT Simulation"}</span>
          </button>
        </form>
      </div>
    </SidebarLayout>
  );
}
