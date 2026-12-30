"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function SecurityAndAuditLogsPage() {
  const [flags, setFlags] = useState<any[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      authenticatedFetch("/api/fmge/admin/feature-flags").then((r) => r.json()),
      authenticatedFetch("/api/fmge/admin/audit-logs").then((r) => r.json()),
    ])
      .then(([flagData, logData]) => {
        if (!flagData?.success) throw new Error(flagData?.detail || "Access denied.");
        setFlags(flagData.flags || []);
        setAuditLogs(logData.logs || []);
      })
      .catch((err) => setError(err?.message || "Failed to load admin security panel."))
      .finally(() => setLoading(false));
  }, []);

  const toggleFlag = async (key: string, currentEnabled: boolean) => {
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/admin/feature-flags", {
        method: "POST",
        body: JSON.stringify({ key, enabled: !currentEnabled }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Toggle failed.");
      setFlags((prev) => prev.map((f) => (f.key === key ? { ...f, enabled: data.enabled } : f)));
    } catch (err: any) {
      setError(err?.message || "Could not update feature flag.");
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-6xl">
        <Link href="/admin" className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 hover:text-rose-600">
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Super Admin Command Center</span>
        </Link>

        <div>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Security Center &amp; Feature Flags</h1>
          <p className="text-xs text-slate-500">Database-persisted feature flags and administrative audit logs.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading security center...</div>
        ) : (
          <>
            <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
              <h3 className="font-extrabold text-base">Feature Flags Registry</h3>
              <div className="space-y-2 text-xs">
                {flags.map((f) => (
                  <div key={f.key} className="p-3.5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between">
                    <div>
                      <span className="font-bold">{f.name}</span>
                      <span className="text-[10px] font-mono text-slate-400 block">{f.key}</span>
                    </div>
                    <button
                      onClick={() => toggleFlag(f.key, f.enabled)}
                      className={`px-3 py-1.5 rounded-xl font-bold ${
                        f.enabled ? "bg-teal-600 text-white" : "bg-slate-200 dark:bg-slate-800 text-slate-500"
                      }`}
                    >
                      {f.enabled ? "ENABLED" : "DISABLED"}
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
              <h3 className="font-extrabold text-base">Administrative Audit Log</h3>
              {auditLogs.length === 0 ? (
                <div className="text-xs text-slate-500">No admin actions recorded yet.</div>
              ) : (
                <div className="space-y-2 text-xs font-mono">
                  {auditLogs.map((log) => (
                    <div key={log.id} className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-slate-300 flex items-center justify-between">
                      <div>
                        <span className="text-teal-400 font-bold">[{log.admin_user_id}]</span> {log.action}
                      </div>
                      <span className="text-slate-500 text-[11px]">{log.created_at}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </SidebarLayout>
  );
}
