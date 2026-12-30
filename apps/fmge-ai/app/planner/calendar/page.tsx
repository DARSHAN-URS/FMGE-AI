"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function CalendarPage() {
  const [events, setEvents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/study-planner/calendar")
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to load calendar events.");
        setEvents(data.events || []);
      })
      .catch((err) => setError(err?.message || "Could not load study calendar."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-4xl">
        <div>
          <Link href="/planner" className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 hover:text-teal-600 mb-2">
            <ArrowLeft className="w-4 h-4" />
            <span>Back to Planner Hub</span>
          </Link>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Study Calendar</h1>
          <p className="text-xs text-slate-500">Live schedule of planner sessions and CBT mocks from PostgreSQL.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-3">
          {loading ? (
            <div className="text-xs text-slate-500">Loading schedule...</div>
          ) : events.length === 0 ? (
            <div className="text-xs text-slate-500">No calendar events yet. Generate a study plan or attempt a mock exam.</div>
          ) : (
            events.map((ev, idx) => (
              <div key={ev.id || idx} className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs">
                <div>
                  <span className="font-mono font-bold text-teal-600 mr-2">{ev.day}</span>
                  <span className="font-bold">{ev.title}</span>
                  <span className="text-slate-500 ml-2">({ev.subject})</span>
                </div>
                <span className="font-bold uppercase text-[10px] px-2.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800">
                  {ev.status}
                </span>
              </div>
            ))
          )}
        </div>
      </div>
    </SidebarLayout>
  );
}
