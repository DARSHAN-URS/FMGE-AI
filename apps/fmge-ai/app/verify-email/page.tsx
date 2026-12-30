"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Mail, ArrowLeft, CheckCircle2, AlertCircle } from "lucide-react";
import { supabase, isSupabaseConfigured } from "@/lib/supabaseClient";

export default function VerifyEmailPage() {
  const [email, setEmail] = useState("");
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleResend = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!isSupabaseConfigured()) {
      setError("Supabase Auth is not configured in this environment.");
      return;
    }
    setSending(true);
    try {
      const { error: resendErr } = await supabase.auth.resend({
        type: "signup",
        email: email.trim(),
      });
      if (resendErr) throw new Error(resendErr.message);
      setSent(true);
    } catch (err: any) {
      setError(err?.message || "Failed to resend verification email.");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="min-h-screen pt-32 pb-20 flex items-center justify-center px-4 sm:px-6 lg:px-8 bg-gradient-to-b from-slate-50 via-teal-50/20 to-white dark:from-slate-950 dark:via-slate-900 dark:to-slate-950">
      <div className="max-w-md w-full glass-panel p-8 rounded-2xl shadow-2xl border border-slate-200 dark:border-slate-800 space-y-6 text-center">
        <div className="w-14 h-14 rounded-2xl bg-teal-100 dark:bg-teal-950 text-teal-600 flex items-center justify-center mx-auto">
          <Mail className="w-7 h-7" />
        </div>
        <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white">Check Your Inbox</h1>
        <p className="text-xs text-slate-500 leading-relaxed">
          We sent a verification link to your email address. Open that link to activate your FMGE AI account before signing in.
        </p>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2 text-left">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {sent ? (
          <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/50 border border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300 text-xs flex items-center justify-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>Verification email re-sent. Please check your inbox and spam folder.</span>
          </div>
        ) : (
          <form onSubmit={handleResend} className="space-y-3 text-left pt-2">
            <label className="block text-[11px] font-bold text-slate-600 dark:text-slate-300">
              Didn&apos;t receive the link? Resend verification:
            </label>
            <div className="flex gap-2">
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="flex-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs"
              />
              <button
                type="submit"
                disabled={sending}
                className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white text-xs font-bold"
              >
                {sending ? "Sending..." : "Resend"}
              </button>
            </div>
          </form>
        )}

        <Link href="/login" className="inline-flex items-center gap-1.5 text-xs font-bold text-teal-600 hover:underline pt-2">
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Proceed to Login</span>
        </Link>
      </div>
    </div>
  );
}
