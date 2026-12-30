"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Brain, Activity, Dna, Microscope, Bug, Pill, Scale, Users,
  Stethoscope, Scissors, HeartPulse, Baby, Bone, Eye, Ear,
  Sparkles, BrainCircuit, Scan, Syringe, ChevronRight, AlertCircle
} from "lucide-react";
import { getApiBaseUrl } from "@/lib/api";

interface SubjectItem {
  id: string;
  name: string;
  category: string;
  weightage_qs: number;
  high_yield_topics: string[];
  icon: string;
}

const iconMap: Record<string, React.ReactNode> = {
  Brain: <Brain className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Activity: <Activity className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Dna: <Dna className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Microscope: <Microscope className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Bug: <Bug className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Pill: <Pill className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Scale: <Scale className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Users: <Users className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Stethoscope: <Stethoscope className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Scissors: <Scissors className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  HeartPulse: <HeartPulse className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Baby: <Baby className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Bone: <Bone className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Eye: <Eye className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Ear: <Ear className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Sparkles: <Sparkles className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  BrainCircuit: <BrainCircuit className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Scan: <Scan className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
  Syringe: <Syringe className="w-5 h-5 text-teal-600 dark:text-teal-400" />,
};

export function SubjectsGrid() {
  const [subjects, setSubjects] = useState<SubjectItem[]>([]);
  const [activeCategory, setActiveCategory] = useState<string>("All");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${getApiBaseUrl()}/api/fmge/subjects`)
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`HTTP ${res.status}`))))
      .then((data) => {
        if (data.success && Array.isArray(data.subjects)) {
          setSubjects(data.subjects);
        } else {
          setError("Could not load FMGE subjects.");
        }
      })
      .catch((err) => setError(err?.message || "Failed to load subjects from backend."))
      .finally(() => setLoading(false));
  }, []);

  const categories = ["All", "Pre-Clinical", "Para-Clinical", "Clinical"];
  const filteredSubjects =
    activeCategory === "All" ? subjects : subjects.filter((s) => s.category === activeCategory);

  return (
    <section className="py-20 bg-slate-950 text-white border-t border-slate-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-3xl mx-auto space-y-4">
          <span className="text-xs font-extrabold uppercase tracking-wider text-teal-400 bg-teal-950/90 px-3.5 py-1.5 rounded-full border border-teal-800">
            NBE Syllabus Alignment
          </span>
          <h2 className="text-3xl sm:text-4xl font-extrabold text-white">
            Comprehensive Coverage Across All <span className="gradient-text">19 FMGE Subjects</span>
          </h2>
          <p className="text-slate-300 text-base">
            Every subject includes high-yield revision topics, image-based questions, and previous years&apos; NBE exam patterns.
          </p>

          <div className="flex flex-wrap justify-center gap-2 pt-4">
            {categories.map((cat) => (
              <button
                key={cat}
                onClick={() => setActiveCategory(cat)}
                className={`px-4 py-2 rounded-xl text-xs font-bold transition-all ${
                  activeCategory === cat
                    ? "bg-teal-600 text-white shadow-md shadow-teal-600/30"
                    : "bg-slate-900 text-slate-300 hover:bg-slate-800 border border-slate-800"
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>

        {error && (
          <div className="mt-8 p-4 rounded-2xl bg-rose-950/70 border border-rose-800 text-rose-200 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="mt-12 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {loading ? (
            <div className="col-span-full text-center text-xs text-slate-400 py-8">Loading FMGE syllabus catalog...</div>
          ) : (
            filteredSubjects.map((sub) => (
              <Link
                key={sub.id}
                href={`/qbank?subject=${encodeURIComponent(sub.id)}`}
                className="p-6 rounded-3xl border border-slate-800 bg-slate-900/90 hover:bg-slate-850 hover:border-teal-500/50 shadow-xl transition-all group flex flex-col justify-between text-white"
              >
                <div>
                  <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                    <div className="flex items-center gap-3">
                      <div className="p-2.5 rounded-2xl bg-teal-950/80 border border-teal-800 text-teal-400 group-hover:scale-110 transition-transform">
                        {iconMap[sub.icon] || <Stethoscope className="w-5 h-5 text-teal-400" />}
                      </div>
                      <div>
                        <h3 className="font-extrabold text-base text-white group-hover:text-teal-400 transition-colors">
                          {sub.name}
                        </h3>
                        <span className="text-[11px] font-semibold text-slate-400">{sub.category}</span>
                      </div>
                    </div>
                    <span className="text-xs font-black text-teal-300 bg-teal-950/90 px-3 py-1 rounded-full border border-teal-800">
                      ~{sub.weightage_qs} Qs
                    </span>
                  </div>

                  <div className="mt-4">
                    <span className="text-[11px] font-extrabold uppercase tracking-wider text-slate-400">
                      High Yield Focus:
                    </span>
                    <div className="flex flex-wrap gap-1.5 mt-2">
                      {(sub.high_yield_topics || []).map((t, idx) => (
                        <span
                          key={idx}
                          className="text-[11px] font-medium bg-slate-950 text-slate-200 px-2.5 py-1 rounded-lg border border-slate-800"
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="mt-6 pt-3.5 border-t border-slate-800 flex items-center justify-between text-xs font-bold text-teal-400 group-hover:translate-x-1 transition-transform">
                  <span>Practice {sub.name} MCQs</span>
                  <ChevronRight className="w-4 h-4" />
                </div>
              </Link>
            ))
          )}
        </div>
      </div>
    </section>
  );
}
