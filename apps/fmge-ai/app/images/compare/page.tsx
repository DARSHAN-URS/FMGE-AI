"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function ImageComparePage() {
  const [cases, setCases] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/images/compare")
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to load image comparison pairs.");
        setCases(data.cases || []);
      })
      .catch((err) => setError(err?.message || "Failed to load image pairs."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-6xl">
        <div>
          <Link href="/images" className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 hover:text-teal-600 mb-2">
            <ArrowLeft className="w-4 h-4" />
            <span>Back to Image Lab Directory</span>
          </Link>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Side-by-Side Image Comparison</h1>
          <p className="text-xs text-slate-500">Compare visual findings across your database cases.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading image pairs...</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {cases.slice(0, 4).map((c) => (
              <div key={c.id} className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-3">
                <span className="text-[10px] font-bold uppercase px-2.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-700">
                  {c.domain} • {c.modality}
                </span>
                <h3 className="font-extrabold text-sm text-slate-900 dark:text-white">{c.title}</h3>
                <div className="rounded-xl overflow-hidden bg-slate-950 h-60 flex items-center justify-center p-2">
                  <img src={c.image_url} alt={c.title} className="max-h-56 object-contain rounded" />
                </div>
                <p className="text-xs text-slate-500">{c.visual_findings?.summary || c.visual_findings?.diagnosis}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </SidebarLayout>
  );
}
