"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, Plus, Upload, Copy, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function BatchesManagerPage() {
  const [batches, setBatches] = useState<any[]>([]);
  const [batchName, setBatchName] = useState("");
  const [department, setDepartment] = useState("General Medicine");
  const [csvBatchId, setCsvBatchId] = useState("");
  const [csvText, setCsvText] = useState("");
  const [copiedCode, setCopiedCode] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadBatches = () => {
    authenticatedFetch("/api/fmge/institutions/batches")
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to load batches.");
        const list = data.batches || [];
        setBatches(list);
        if (list[0] && !csvBatchId) setCsvBatchId(list[0].id);
      })
      .catch((err) => setError(err?.message || "Could not load batches."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadBatches();
  }, []);

  const handleCreateBatch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!batchName.trim()) return;
    setError(null);
    try {
      const today = new Date().toISOString().slice(0, 10);
      const res = await authenticatedFetch("/api/fmge/institutions/create-batch", {
        method: "POST",
        body: JSON.stringify({
          name: batchName.trim(),
          department: department.trim(),
          start_date: today,
          end_date: "2026-12-31",
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Could not create batch.");
      setBatchName("");
      loadBatches();
    } catch (err: any) {
      setError(err?.message || "Batch creation failed.");
    }
  };

  const handleBulkImport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!csvBatchId || !csvText.trim()) return;
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/institutions/bulk-import", {
        method: "POST",
        body: JSON.stringify({ batch_id: csvBatchId, csv_text: csvText }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Bulk import failed.");
      setCsvText("");
      loadBatches();
    } catch (err: any) {
      setError(err?.message || "Import failed.");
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
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Batch &amp; Student Management</h1>
          <p className="text-xs text-slate-500">Create cohorts and import candidates into your institution database.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleCreateBatch} className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          <input
            type="text"
            required
            value={batchName}
            onChange={(e) => setBatchName(e.target.value)}
            placeholder="Batch name (e.g. FMGE Dec 2026 A)"
            className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
          />
          <input
            type="text"
            required
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
            placeholder="Department"
            className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
          />
          <button type="submit" className="px-4 py-2 rounded-xl bg-teal-600 text-white font-bold flex items-center justify-center gap-1.5">
            <Plus className="w-4 h-4" />
            <span>Create Batch</span>
          </button>
        </form>

        {batches.length > 0 && (
          <form onSubmit={handleBulkImport} className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-3 text-xs">
            <div className="font-bold flex items-center gap-1.5">
              <Upload className="w-4 h-4 text-teal-600" />
              <span>Bulk Student Import (CSV: name,email per line)</span>
            </div>
            <select
              value={csvBatchId}
              onChange={(e) => setCsvBatchId(e.target.value)}
              className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
            >
              {batches.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.name}
                </option>
              ))}
            </select>
            <textarea
              rows={3}
              value={csvText}
              onChange={(e) => setCsvText(e.target.value)}
              placeholder={"name,email\nStudent Name,student@example.com"}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 font-mono"
            />
            <button type="submit" className="px-4 py-2 rounded-xl bg-slate-900 text-white font-bold">
              Import Students
            </button>
          </form>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading batches...</div>
        ) : (
          <div className="space-y-4">
            {batches.map((b) => (
              <div key={b.id} className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 flex items-center justify-between">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <h3 className="font-extrabold text-base">{b.name}</h3>
                    <span className="text-[10px] font-mono font-bold text-teal-600 bg-teal-50 px-2 py-0.5 rounded">
                      {b.enrollment_code}
                    </span>
                    <button
                      type="button"
                      onClick={() => {
                        navigator.clipboard?.writeText(b.enrollment_code);
                        setCopiedCode(b.enrollment_code);
                      }}
                    >
                      <Copy className="w-3.5 h-3.5 text-slate-400" />
                    </button>
                    {copiedCode === b.enrollment_code && <span className="text-[10px] text-emerald-600">Copied</span>}
                  </div>
                  <p className="text-xs text-slate-500">{b.department}</p>
                </div>
                <span className="text-xs font-bold">
                  {b.enrolled_count ?? 0} / {b.max_students}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </SidebarLayout>
  );
}
