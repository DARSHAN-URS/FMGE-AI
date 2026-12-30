"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, ShieldCheck, ExternalLink, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function CertificatesShowcasePage() {
  const [certificates, setCertificates] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/achievements/certificates")
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to load certificates.");
        setCertificates(data.certificates || []);
      })
      .catch((err) => setError(err?.message || "Could not load certificates."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-5xl">
        <Link href="/achievements" className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 hover:text-teal-600">
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Achievements Hub</span>
        </Link>

        <div>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Verifiable Digital Certificates</h1>
          <p className="text-xs text-slate-500">Credentials earned by passing mock evaluations in your account.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading certificates...</div>
        ) : certificates.length === 0 ? (
          <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 text-xs text-slate-500">
            No certificates issued yet. Pass an NBE CBT Mock Test (&ge; 50%) to earn your first verified credential.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {certificates.map((cert) => (
              <div key={cert.id} className="glass-panel p-6 rounded-3xl border border-teal-200 dark:border-slate-800 space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-bold text-teal-600 bg-teal-50 dark:bg-teal-950 px-2.5 py-0.5 rounded border">
                    ID: {cert.id}
                  </span>
                  <span className="text-[10px] font-bold text-emerald-600 bg-emerald-50 dark:bg-emerald-950 px-2 py-0.5 rounded flex items-center gap-1">
                    <ShieldCheck className="w-3 h-3" />
                    <span>{cert.status}</span>
                  </span>
                </div>
                <h3 className="font-extrabold text-base text-slate-900 dark:text-white">{cert.title}</h3>
                <p className="text-xs text-slate-500">Issued to: {cert.student_name}</p>
                <p className="text-xs text-slate-500">Issuer: {cert.issuer} • Date: {cert.issue_date}</p>
                <div className="pt-3 border-t border-slate-100 dark:border-slate-800">
                  <Link href={`/verify/${encodeURIComponent(cert.id)}`} className="text-xs font-bold text-teal-600 hover:underline flex items-center gap-1">
                    <ExternalLink className="w-3.5 h-3.5" />
                    <span>Public Verification Portal</span>
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </SidebarLayout>
  );
}
