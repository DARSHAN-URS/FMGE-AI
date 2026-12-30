"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { Eye, Layers, Maximize2, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

interface ImageCaseItem {
  id: string;
  lab_id: string;
  title: string;
  domain: string;
  modality: string;
  image_url: string;
}

export default function ImageLabDirectoryPage() {
  const [images, setImages] = useState<ImageCaseItem[]>([]);
  const [dailyChallenge, setDailyChallenge] = useState<ImageCaseItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      authenticatedFetch("/api/fmge/images/catalog").then((r) => r.json()),
      authenticatedFetch("/api/fmge/images/daily-challenge").then((r) => r.json()),
    ])
      .then(([catData, dailyData]) => {
        if (catData?.success) setImages(catData.images || []);
        if (dailyData?.success) setDailyChallenge(dailyData.challenge || null);
      })
      .catch((err) => setError(err?.message || "Failed to load medical image catalog."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-7xl">
        <div className="glass-panel p-8 rounded-3xl border border-teal-200 dark:border-slate-800 bg-gradient-to-r from-teal-900 via-slate-900 to-slate-950 text-white space-y-4 shadow-2xl">
          <span className="text-xs font-bold text-teal-300 bg-teal-950 px-3 py-1 rounded-full border border-teal-800">
            Educational PACS Medical Workstation
          </span>
          <h1 className="text-3xl font-extrabold tracking-tight">
            AI Radiology, Pathology &amp; <span className="text-teal-400">Medical Image Lab</span>
          </h1>
          <p className="text-xs text-slate-300 max-w-2xl leading-relaxed">
            Practice visual diagnosis with interactive zoom/contrast sliders, annotation bounding-box grading, and IBQ quizzes.
          </p>

          <div className="pt-2 flex flex-wrap gap-3">
            {images[0] && (
              <Link
                href={`/images/viewer?id=${encodeURIComponent(images[0].id)}`}
                className="px-6 py-3 rounded-xl bg-teal-500 hover:bg-teal-400 text-slate-950 font-bold text-xs shadow-lg flex items-center gap-2"
              >
                <Maximize2 className="w-4 h-4" />
                <span>Launch Educational PACS Workstation</span>
              </Link>
            )}
            <Link
              href="/images/compare"
              className="px-6 py-3 rounded-xl bg-white/10 hover:bg-white/20 text-white border border-white/20 font-bold text-xs flex items-center gap-2"
            >
              <Layers className="w-4 h-4 text-teal-300" />
              <span>Side-by-Side Comparison</span>
            </Link>
            <Link
              href="/images/quiz"
              className="px-6 py-3 rounded-xl bg-white/10 hover:bg-white/20 text-white border border-white/20 font-bold text-xs flex items-center gap-2"
            >
              <Eye className="w-4 h-4 text-amber-300" />
              <span>Visual IBQ Quiz</span>
            </Link>
          </div>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {dailyChallenge && (
          <div className="glass-panel p-6 rounded-2xl border border-amber-200 dark:border-amber-900/60 bg-amber-50/50 dark:bg-amber-950/20 flex flex-col sm:flex-row items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 rounded-2xl bg-amber-500 text-slate-950 flex items-center justify-center shrink-0">
                <Eye className="w-6 h-6" />
              </div>
              <div>
                <h3 className="font-extrabold text-base text-slate-900 dark:text-white">
                  Daily Visual Case: {dailyChallenge.title}
                </h3>
                <p className="text-xs text-slate-600 dark:text-slate-300">
                  {dailyChallenge.domain} • {dailyChallenge.modality}
                </p>
              </div>
            </div>
            <Link
              href={`/images/viewer?id=${encodeURIComponent(dailyChallenge.id)}`}
              className="px-6 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs shrink-0"
            >
              Open Challenge
            </Link>
          </div>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading medical image library...</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {images.map((img) => (
              <div
                key={img.id}
                className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4 flex flex-col justify-between"
              >
                <div className="space-y-2">
                  <div className="h-40 rounded-xl overflow-hidden bg-slate-950">
                    <img src={img.image_url} alt={img.title} className="w-full h-full object-cover" />
                  </div>
                  <span className="inline-block text-[10px] font-bold text-teal-600 uppercase bg-teal-50 dark:bg-teal-950 px-2.5 py-0.5 rounded">
                    {img.domain}
                  </span>
                  <h3 className="font-extrabold text-sm text-slate-900 dark:text-white">{img.title}</h3>
                  <p className="text-xs text-slate-500">{img.modality}</p>
                </div>

                <Link
                  href={`/images/viewer?id=${encodeURIComponent(img.id)}`}
                  className="w-full py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white font-bold text-xs text-center"
                >
                  Inspect &amp; Annotate
                </Link>
              </div>
            ))}
          </div>
        )}
      </div>
    </SidebarLayout>
  );
}
