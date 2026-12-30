"use client";

import React, { useEffect, useState } from "react";
import { Star, CheckCircle, AlertCircle } from "lucide-react";
import { getApiBaseUrl } from "@/lib/api";

interface Testimonial {
  id: string;
  name: string;
  college: string;
  score_before: number;
  score_after: number;
  fmge_attempt: string;
  quote: string;
  avatar?: string;
}

export function SuccessStoriesSection() {
  const [testimonials, setTestimonials] = useState<Testimonial[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${getApiBaseUrl()}/api/fmge/testimonials`)
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`HTTP ${res.status}`))))
      .then((data) => {
        if (data.success && Array.isArray(data.testimonials)) {
          setTestimonials(data.testimonials);
        }
      })
      .catch((err) => setError(err?.message || "Failed to load testimonials."));
  }, []);

  if (!error && testimonials.length === 0) {
    return null;
  }

  return (
    <section className="py-20 bg-slate-50 dark:bg-slate-950 border-t border-slate-200 dark:border-slate-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-3xl mx-auto space-y-4">
          <span className="text-xs font-bold uppercase tracking-wider text-teal-600 dark:text-teal-400 bg-teal-50 dark:bg-teal-950 px-3 py-1 rounded-full border border-teal-200 dark:border-teal-800">
            Student Stories
          </span>
          <h2 className="text-3xl sm:text-4xl font-extrabold text-slate-900 dark:text-white">
            Built for <span className="gradient-text">Foreign Medical Graduates</span>
          </h2>
          <p className="text-slate-600 dark:text-slate-300 text-base">
            Designed around the clinical vignette depth and time management demands of NBE FMGE and NMC NExT.
          </p>
        </div>

        {error && (
          <div className="mt-8 p-4 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="mt-12 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {testimonials.map((item) => (
            <div
              key={item.id}
              className="p-6 sm:p-7 rounded-3xl bg-slate-900/95 border border-slate-800 shadow-2xl flex flex-col justify-between text-white"
            >
              <div>
                <div className="flex items-center justify-between pb-4 border-b border-slate-800">
                  <div>
                    <h4 className="font-extrabold text-sm text-white">{item.name}</h4>
                    <p className="text-[11px] text-teal-400 font-medium">{item.college}</p>
                  </div>
                </div>

                <div className="my-4 p-3.5 rounded-2xl bg-teal-950/80 border border-teal-800/80 flex items-center justify-between">
                  <span className="text-xs font-bold text-teal-300">Score Progress:</span>
                  <div className="flex items-center gap-2 font-bold text-xs">
                    <span className="text-slate-400 line-through">{item.score_before}</span>
                    <span className="text-emerald-400 text-sm font-extrabold">→ {item.score_after} Marks</span>
                  </div>
                </div>

                <p className="text-xs text-slate-200 italic leading-relaxed">&ldquo;{item.quote}&rdquo;</p>
              </div>

              <div className="mt-6 pt-4 border-t border-slate-800 flex items-center justify-between text-xs text-emerald-400 font-bold">
                <span className="flex items-center gap-1.5">
                  <CheckCircle className="w-4 h-4 text-emerald-400" />
                  <span>{item.fmge_attempt}</span>
                </span>
                <span className="flex text-amber-400 gap-0.5">
                  <Star className="w-3.5 h-3.5 fill-amber-400" />
                  <Star className="w-3.5 h-3.5 fill-amber-400" />
                  <Star className="w-3.5 h-3.5 fill-amber-400" />
                  <Star className="w-3.5 h-3.5 fill-amber-400" />
                  <Star className="w-3.5 h-3.5 fill-amber-400" />
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
