"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ShieldCheck, ArrowLeft, AlertCircle } from "lucide-react";
import { getApiBaseUrl } from "@/lib/api";

export default function CertificateVerificationPortalPage({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = React.use(params);
  const certId = resolvedParams.id;
  const [cert, setCert] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${getApiBaseUrl()}/api/fmge/achievements/verify/${encodeURIComponent(certId)}`)
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Certificate ID not found.");
        setCert(data.certificate);
      })
      .catch((err) => setError(err?.message || "Verification failed."))
      .finally(() => setLoading(false));
  }, [certId]);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col justify-center items-center p-6">
      <div className="max-w-xl w-full glass-panel p-8 rounded-3xl border border-teal-500/30 bg-slate-900 text-center space-y-6 shadow-2xl">
        {loading ? (
          <div className="text-xs text-slate-400 py-8">Verifying credential registry...</div>
        ) : error || !cert ? (
          <div className="space-y-4">
            <AlertCircle className="w-12 h-12 text-rose-400 mx-auto" />
            <h1 className="text-xl font-extrabold text-white">Certificate Not Verified</h1>
            <p className="text-xs text-rose-300">{error || `No certificate matches ID ${certId}.`}</p>
            <Link href="/certificates" className="inline-flex items-center gap-1.5 text-xs font-bold text-teal-400 hover:underline">
              <ArrowLeft className="w-4 h-4" />
              <span>Return to Certificates</span>
            </Link>
          </div>
        ) : (
          <>
            <div className="w-16 h-16 rounded-full bg-emerald-950 text-emerald-400 flex items-center justify-center mx-auto ring-4 ring-emerald-500/20">
              <ShieldCheck className="w-8 h-8" />
            </div>
            <div>
              <span className="text-[11px] font-bold text-emerald-400 bg-emerald-950 px-3 py-1 rounded-full border border-emerald-800 uppercase">
                Verified Digital Credential
              </span>
              <h1 className="text-2xl font-extrabold text-white mt-2">{cert.title}</h1>
              <p className="text-xs text-slate-400">ID: {cert.id}</p>
            </div>
            <div className="p-5 rounded-2xl bg-slate-950 border border-slate-800 text-left text-xs space-y-2.5">
              <div className="flex justify-between">
                <span className="text-slate-400">Candidate Name:</span>
                <span className="font-bold text-white">{cert.student_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Issuing Authority:</span>
                <span className="font-bold text-slate-200">{cert.issuer}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Issue Date:</span>
                <span className="font-mono text-slate-300">{cert.issue_date}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Registry Status:</span>
                <span className="font-mono text-emerald-400">{cert.status}</span>
              </div>
            </div>
            <Link href="/certificates" className="inline-flex items-center gap-1.5 text-xs font-bold text-teal-400 hover:underline">
              <ArrowLeft className="w-4 h-4" />
              <span>Return to Certificates</span>
            </Link>
          </>
        )}
      </div>
    </div>
  );
}
