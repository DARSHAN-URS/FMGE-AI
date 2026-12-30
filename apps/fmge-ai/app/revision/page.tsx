"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { Layers, RotateCw, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function RevisionPage() {
  const [items, setItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/study-planner/revision")
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to load revision queue.");
        setItems(data.revision_items || []);
      })
      .catch((err) => setError(err?.message || "Could not load spaced repetition items."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-4xl">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-teal-600 dark:text-teal-400 bg-teal-50 dark:bg-teal-950 px-3 py-1 rounded-full border border-teal-200 dark:border-teal-800">
            Missed-Question Spaced Repetition
          </span>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white mt-2">Revision Center</h1>
          <p className="text-xs text-slate-500">Topics surfaced directly from your missed QBank and Mock attempts.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading revision queue...</div>
        ) : items.length === 0 ? (
          <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 text-xs text-slate-500 space-y-2">
            <div className="flex items-center gap-2 font-bold text-slate-700 dark:text-slate-200">
              <Layers className="w-4 h-4 text-teal-600" />
              <span>Revision Queue Clear</span>
            </div>
            <p>
              Questions you answer incorrectly in the QBank automatically appear here for spaced-repetition review.{" "}
              <Link href="/qbank" className="text-teal-600 font-bold hover:underline">
                Practice QBank
              </Link>
              .
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {items.map((item) => (
              <div
                key={item.id}
                className="glass-panel p-4 rounded-2xl border border-slate-200 dark:border-slate-800 flex items-center justify-between"
              >
                <div>
                  <h4 className="font-bold text-sm text-slate-900 dark:text-white">{item.topic}</h4>
                  <p className="text-xs text-slate-500">
                    {item.subject} • Missed {item.missed_count} time(s)
                  </p>
                </div>
                <Link
                  href={`/qbank/session?subject=${encodeURIComponent(item.subject.toLowerCase())}`}
                  className="px-4 py-2 rounded-xl bg-teal-600 text-white text-xs font-bold flex items-center gap-1"
                >
                  <RotateCw className="w-3.5 h-3.5" />
                  <span>Revise</span>
                </Link>
              </div>
            ))}
          </div>
        )}
      </div>
    </SidebarLayout>
  );
}
