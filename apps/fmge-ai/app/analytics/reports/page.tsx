"use client";

import React, { useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { Download, ArrowLeft, FileText, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function PerformanceReportsPage() {
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleDownload = async () => {
    setDownloading(true);
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/analytics/reports/download");
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Could not export performance report.");
      const blob = new Blob([data.serialized_json], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = data.filename || "fmge_performance_report.json";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      setError(err?.message || "Export failed.");
    } finally {
      setDownloading(false);
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-4xl">
        <div>
          <Link href="/analytics" className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 hover:text-teal-600 mb-2">
            <ArrowLeft className="w-4 h-4" />
            <span>Back to Analytics Dashboard</span>
          </Link>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Downloadable Performance Reports</h1>
          <p className="text-xs text-slate-500">Export your live database performance analytics in structured JSON format.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <FileText className="w-4 h-4 text-teal-600" />
              <h4 className="font-bold text-sm">Master FMGE Performance &amp; 19-Subject Matrix Export</h4>
            </div>
            <p className="text-xs text-slate-500">
              Includes predicted score, mock history, and itemized subject mastery from PostgreSQL.
            </p>
          </div>
          <button
            onClick={handleDownload}
            disabled={downloading}
            className="px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white font-bold text-xs shadow flex items-center gap-1.5 shrink-0"
          >
            <Download className="w-4 h-4" />
            <span>{downloading ? "Exporting..." : "Export Report"}</span>
          </button>
        </div>
      </div>
    </SidebarLayout>
  );
}
