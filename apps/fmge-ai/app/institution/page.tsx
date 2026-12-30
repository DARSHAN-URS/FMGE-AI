"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { Building2, Users, Layers, BookOpen, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function InstitutionAdminDashboardPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [needsRegistration, setNeedsRegistration] = useState(false);
  const [instName, setInstName] = useState("");
  const [instCountry, setInstCountry] = useState("");
  const [error, setError] = useState<string | null>(null);

  const loadOverview = () => {
    setLoading(true);
    setError(null);
    authenticatedFetch("/api/fmge/institutions/overview")
      .then(async (res) => {
        const json = await res.json();
        if (res.status === 404) {
          setNeedsRegistration(true);
          return;
        }
        if (!res.ok) throw new Error(json.detail || `Access denied (HTTP ${res.status})`);
        setData(json);
        setNeedsRegistration(false);
      })
      .catch((err) => setError(err?.message || "Failed to load institution portal."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadOverview();
  }, []);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/institutions/register", {
        method: "POST",
        body: JSON.stringify({ name: instName.trim(), country: instCountry.trim() }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail || "Registration failed.");
      loadOverview();
    } catch (err: any) {
      setError(err?.message || "Could not register institution.");
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-7xl">
        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading institution portal...</div>
        ) : needsRegistration ? (
          <form onSubmit={handleRegister} className="glass-panel p-8 rounded-3xl border border-slate-200 dark:border-slate-800 max-w-xl space-y-4 text-xs">
            <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white">Register Medical Institution</h1>
            <p className="text-slate-500">Create an institutional workspace to manage student cohorts, batches, and assignments.</p>
            <input
              type="text"
              required
              value={instName}
              onChange={(e) => setInstName(e.target.value)}
              placeholder="Medical University Name"
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
            />
            <input
              type="text"
              required
              value={instCountry}
              onChange={(e) => setInstCountry(e.target.value)}
              placeholder="Country"
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
            />
            <button type="submit" className="px-6 py-2.5 rounded-xl bg-teal-600 text-white font-bold">
              Register Institution
            </button>
          </form>
        ) : data && (
          <>
            <div className="glass-panel p-8 rounded-3xl border border-teal-200 dark:border-slate-800 bg-gradient-to-r from-teal-900 via-slate-900 to-slate-950 text-white flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
              <div className="space-y-2">
                <span className="text-xs font-bold text-teal-300 bg-teal-950 px-3 py-1 rounded-full border border-teal-800 inline-flex items-center gap-1">
                  <Building2 className="w-3.5 h-3.5" />
                  <span>Enterprise Institution LMS Portal</span>
                </span>
                <h1 className="text-3xl font-extrabold">{data.institution?.name}</h1>
                <p className="text-xs text-slate-300">{data.institution?.country} • Cohort &amp; Batch Management</p>
              </div>
              <div className="p-5 rounded-2xl bg-white/10 border border-white/15 text-center shrink-0 min-w-[200px]">
                <span className="text-[10px] font-bold uppercase text-slate-300">Enrolled Students</span>
                <div className="text-3xl font-black text-teal-400 mt-1">{data.metrics?.enrolled_students ?? 0}</div>
                <span className="text-xs text-emerald-300 block mt-1">
                  Pass Rate: {data.metrics?.projected_pass_rate}
                </span>
              </div>
            </div>

            <div className="flex flex-wrap justify-end gap-3">
              <Link href="/institution/batches" className="px-4 py-2.5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs font-bold flex items-center gap-1.5">
                <Layers className="w-4 h-4 text-teal-600" />
                <span>Manage Batches &amp; CSV Import</span>
              </Link>
              <Link href="/institution/assignments" className="px-4 py-2.5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs font-bold flex items-center gap-1.5">
                <BookOpen className="w-4 h-4 text-amber-600" />
                <span>Assign Mocks &amp; Cases</span>
              </Link>
              <Link href="/faculty/portal" className="px-4 py-2.5 rounded-xl bg-teal-600 text-white font-bold text-xs flex items-center gap-1.5">
                <Users className="w-4 h-4" />
                <span>Faculty Portal</span>
              </Link>
            </div>
          </>
        )}
      </div>
    </SidebarLayout>
  );
}
