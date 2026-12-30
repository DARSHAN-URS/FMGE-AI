"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, CheckCircle2, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function AIOperationsStudioPage() {
  const [primaryModel, setPrimaryModel] = useState("gpt-4o-mini");
  const [fallbackModel, setFallbackModel] = useState("gemini-2.0-flash");
  const [temperature, setTemperature] = useState(0.2);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/admin/ai-models")
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to load AI configuration.");
        const first = data.configs?.[0];
        if (first) {
          setPrimaryModel(first.primary_model || "gpt-4o-mini");
          setFallbackModel(first.fallback_model || "gemini-2.0-flash");
          setTemperature(Number(first.temperature ?? 0.2));
        }
      })
      .catch((err) => setError(err?.message || "Could not load AI config."))
      .finally(() => setLoading(false));
  }, []);

  const handleSaveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setSaved(false);
    try {
      const res = await authenticatedFetch("/api/fmge/admin/ai-models", {
        method: "POST",
        body: JSON.stringify({
          primary_model: primaryModel,
          fallback_model: fallbackModel,
          temperature,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Save failed.");
      setSaved(true);
    } catch (err: any) {
      setError(err?.message || "Could not save AI config.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-4xl">
        <Link href="/admin" className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 hover:text-rose-600">
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Super Admin Command Center</span>
        </Link>

        <div>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">AI Operations Studio</h1>
          <p className="text-xs text-slate-500">Persist active LLM routing parameters in PostgreSQL.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {saved && (
          <div className="p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950 text-xs text-emerald-800 dark:text-emerald-300 font-bold flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            <span>AI provider settings saved to database.</span>
          </div>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading config...</div>
        ) : (
          <form onSubmit={handleSaveConfig} className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4 text-xs">
            <div>
              <label className="block font-bold mb-1">Primary LLM Model</label>
              <input
                type="text"
                required
                value={primaryModel}
                onChange={(e) => setPrimaryModel(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
              />
            </div>
            <div>
              <label className="block font-bold mb-1">Fallback LLM Model</label>
              <input
                type="text"
                value={fallbackModel}
                onChange={(e) => setFallbackModel(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
              />
            </div>
            <div>
              <label className="block font-bold mb-1">Temperature ({temperature})</label>
              <input
                type="number"
                step="0.1"
                min="0"
                max="1"
                value={temperature}
                onChange={(e) => setTemperature(Number(e.target.value))}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
              />
            </div>
            <button
              type="submit"
              disabled={saving}
              className="px-6 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white font-bold"
            >
              {saving ? "Saving..." : "Save AI Provider Settings"}
            </button>
          </form>
        )}
      </div>
    </SidebarLayout>
  );
}
