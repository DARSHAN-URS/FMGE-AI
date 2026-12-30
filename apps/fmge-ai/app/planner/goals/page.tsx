"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, Plus, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function GoalsPage() {
  const [goals, setGoals] = useState<any[]>([]);
  const [title, setTitle] = useState("");
  const [targetValue, setTargetValue] = useState("");
  const [deadline, setDeadline] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/study-planner/goals")
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to load goals.");
        setGoals(data.goals || []);
      })
      .catch((err) => setError(err?.message || "Could not load goals."))
      .finally(() => setLoading(false));
  }, []);

  const handleAddGoal = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !targetValue.trim() || !deadline.trim()) return;
    setSaving(true);
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/study-planner/goals", {
        method: "POST",
        body: JSON.stringify({
          title: title.trim(),
          target_value: targetValue.trim(),
          current_value: "0",
          deadline: deadline.trim(),
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to save study goal.");
      setGoals((prev) => [data.goal, ...prev]);
      setTitle("");
      setTargetValue("");
      setDeadline("");
    } catch (err: any) {
      setError(err?.message || "Could not add goal.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-4xl">
        <div>
          <Link href="/planner" className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 hover:text-teal-600 mb-2">
            <ArrowLeft className="w-4 h-4" />
            <span>Back to Planner Hub</span>
          </Link>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Study Goals</h1>
          <p className="text-xs text-slate-500">Define personal study targets saved to your account.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleAddGoal} className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 grid grid-cols-1 sm:grid-cols-4 gap-3 text-xs">
          <input
            type="text"
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Goal title"
            className="sm:col-span-2 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
          />
          <input
            type="text"
            required
            value={targetValue}
            onChange={(e) => setTargetValue(e.target.value)}
            placeholder="Target (e.g. 500 MCQs)"
            className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
          />
          <div className="flex gap-2">
            <input
              type="date"
              required
              value={deadline}
              onChange={(e) => setDeadline(e.target.value)}
              className="flex-1 px-2.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
            />
            <button
              type="submit"
              disabled={saving}
              className="px-4 py-2 rounded-xl bg-teal-600 text-white font-bold flex items-center gap-1"
            >
              <Plus className="w-4 h-4" />
              <span>Add</span>
            </button>
          </div>
        </form>

        <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-3">
          <h3 className="font-extrabold text-base text-slate-900 dark:text-white">Active FMGE Study Goals</h3>
          {loading ? (
            <div className="text-xs text-slate-500">Loading goals...</div>
          ) : goals.length === 0 ? (
            <div className="text-xs text-slate-500">No custom study goals added yet.</div>
          ) : (
            <div className="space-y-3">
              {goals.map((g) => (
                <div key={g.id} className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs">
                  <div>
                    <h4 className="font-bold text-slate-900 dark:text-white">{g.title}</h4>
                    <span className="text-slate-500">Target: {g.target_value} • Deadline: {g.deadline}</span>
                  </div>
                  <span className="font-bold text-teal-600">{g.current_value} / {g.target_value}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </SidebarLayout>
  );
}
