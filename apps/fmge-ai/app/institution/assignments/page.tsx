"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, Plus, Calendar, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function AssignmentsManagerPage() {
  const [assignments, setAssignments] = useState<any[]>([]);
  const [batches, setBatches] = useState<any[]>([]);
  const [batchId, setBatchId] = useState("");
  const [title, setTitle] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [instructions, setInstructions] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = () => {
    Promise.all([
      authenticatedFetch("/api/fmge/institutions/assignments").then((r) => r.json()),
      authenticatedFetch("/api/fmge/institutions/batches").then((r) => r.json()),
    ])
      .then(([asgData, bData]) => {
        if (!asgData?.success) throw new Error(asgData?.detail || "Access denied.");
        setAssignments(asgData.assignments || []);
        const list = bData?.batches || [];
        setBatches(list);
        if (list[0] && !batchId) setBatchId(list[0].id);
      })
      .catch((err) => setError(err?.message || "Failed to load assignments."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!batchId || !title.trim() || !dueDate) return;
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/institutions/assignments", {
        method: "POST",
        body: JSON.stringify({
          batch_id: batchId,
          title: title.trim(),
          assignment_type: "Full Mock Test",
          due_date: dueDate,
          instructions: instructions.trim() || "Complete assigned module.",
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Assignment creation failed.");
      setTitle("");
      setInstructions("");
      loadData();
    } catch (err: any) {
      setError(err?.message || "Could not publish assignment.");
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-5xl">
        <Link href="/institution" className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 hover:text-teal-600">
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Institution Dashboard</span>
        </Link>

        <div>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Assignment &amp; Assessment Engine</h1>
          <p className="text-xs text-slate-500">Publish cohort assignments to database-managed batches.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {batches.length > 0 && (
          <form onSubmit={handleCreate} className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-3 text-xs">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <select
                value={batchId}
                onChange={(e) => setBatchId(e.target.value)}
                className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
              >
                {batches.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))}
              </select>
              <input
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Assignment title"
                className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
              />
              <input
                type="date"
                required
                value={dueDate}
                onChange={(e) => setDueDate(e.target.value)}
                className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
              />
            </div>
            <input
              type="text"
              value={instructions}
              onChange={(e) => setInstructions(e.target.value)}
              placeholder="Instructions for students"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
            />
            <button type="submit" className="px-5 py-2 rounded-xl bg-teal-600 text-white font-bold inline-flex items-center gap-1.5">
              <Plus className="w-4 h-4" />
              <span>Publish Assignment</span>
            </button>
          </form>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading assignments...</div>
        ) : (
          <div className="space-y-4">
            {assignments.map((asg) => (
              <div key={asg.id} className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 flex items-center justify-between">
                <div className="space-y-1">
                  <span className="text-[10px] font-bold text-teal-600 bg-teal-50 px-2 py-0.5 rounded">{asg.assignment_type}</span>
                  <h3 className="font-extrabold text-base">{asg.title}</h3>
                  <p className="text-xs text-slate-500 flex items-center gap-1">
                    <Calendar className="w-3.5 h-3.5" />
                    <span>Due: {asg.due_date}</span>
                  </p>
                </div>
                <span className="text-xs font-bold text-emerald-600">{asg.status}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </SidebarLayout>
  );
}
