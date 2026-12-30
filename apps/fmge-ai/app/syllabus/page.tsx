import React from "react";
import Link from "next/link";
import { BookOpen, CheckCircle, AlertCircle } from "lucide-react";

export const dynamic = "force-dynamic";

export default async function SyllabusPage() {
  const apiBase = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/+$/, "");
  let subjectsData: any[] = [];
  let error: string | null = null;

  try {
    const res = await fetch(`${apiBase}/api/fmge/subjects`, { cache: "no-store" });
    if (!res.ok) {
      error = `Syllabus service returned HTTP ${res.status}.`;
    } else {
      const data = await res.json();
      subjectsData = data.subjects || [];
    }
  } catch (err: any) {
    error = err?.message || "Could not connect to syllabus backend.";
  }

  return (
    <div className="pt-32 pb-20 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-12 text-white">
      <div className="text-center max-w-3xl mx-auto space-y-4">
        <span className="text-xs font-extrabold uppercase tracking-wider text-teal-400 bg-teal-950/90 px-3.5 py-1.5 rounded-full border border-teal-800">
          Official NBE Blueprint
        </span>
        <h1 className="text-4xl sm:text-5xl font-extrabold text-white tracking-tight">
          FMGE &amp; NExT <span className="gradient-text">19 Subject Syllabus Explorer</span>
        </h1>
        <p className="text-slate-300 text-base leading-relaxed">
          Complete high-yield topic directory served live from the FMGE curriculum database.
        </p>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-950/70 border border-rose-800 text-rose-200 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {subjectsData.map((sub) => (
          <Link
            key={sub.id}
            href={`/qbank?subject=${encodeURIComponent(sub.id)}`}
            className="p-6 rounded-3xl bg-slate-900/90 border border-slate-800 shadow-xl space-y-4 hover:border-teal-500/40 transition-all text-white block"
          >
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <h3 className="font-extrabold text-base text-white flex items-center gap-2">
                <BookOpen className="w-4 h-4 text-teal-400" />
                <span>{sub.name}</span>
              </h3>
              <span className="text-xs font-black text-teal-300 bg-teal-950/90 px-3 py-1 rounded-full border border-teal-800">
                ~{sub.weightage_qs} Qs
              </span>
            </div>

            <div className="space-y-2 pt-1">
              <span className="text-[11px] font-extrabold text-slate-400 uppercase tracking-wider">High-Yield Topics:</span>
              <ul className="space-y-1.5 text-xs text-slate-200">
                {(sub.high_yield_topics || []).map((t: string, i: number) => (
                  <li key={i} className="flex items-center gap-2">
                    <CheckCircle className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                    <span className="font-medium">{t}</span>
                  </li>
                ))}
              </ul>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
