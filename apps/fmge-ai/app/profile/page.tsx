"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { User, Laptop, Bell, ShieldCheck, ExternalLink, AlertCircle, CheckCircle2 } from "lucide-react";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { authenticatedFetch } from "@/lib/api";
import { useAuth } from "@/components/common/AuthContext";

interface DeviceSession {
  id: string;
  device: string;
  ip_address: string;
  location: string;
  is_active: boolean;
  last_active: string | null;
}

interface SSOProduct {
  id: string;
  name: string;
  description: string;
  url: string;
  active: boolean;
  plan: string;
}

export default function ProfileSettingsPage() {
  const { refreshProfile } = useAuth();
  const [activeTab, setActiveTab] = useState<"profile" | "sso" | "sessions" | "notifications">("profile");

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [medicalCollege, setMedicalCollege] = useState("");
  const [country, setCountry] = useState("");
  const [targetExam, setTargetExam] = useState("FMGE Dec 2026");

  const [ssoProducts, setSsoProducts] = useState<SSOProduct[]>([]);
  const [sessions, setSessions] = useState<DeviceSession[]>([]);
  const [emailNotif, setEmailNotif] = useState(true);
  const [whatsappNotif, setWhatsappNotif] = useState(true);
  const [studyReminders, setStudyReminders] = useState(true);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      authenticatedFetch("/api/fmge/auth/profile").then((r) => r.json()),
      authenticatedFetch("/api/fmge/auth/sso-products").then((r) => r.json()),
      authenticatedFetch("/api/fmge/auth/sessions").then((r) => r.json()),
      authenticatedFetch("/api/fmge/notifications/preferences").then((r) => r.json()),
    ])
      .then(([profRes, ssoRes, sessRes, prefRes]) => {
        if (profRes?.profile) {
          setFullName(profRes.profile.full_name || "");
          setEmail(profRes.profile.email || "");
          setMedicalCollege(profRes.profile.medical_college || "");
          setCountry(profRes.profile.country_of_study || "");
          setTargetExam(profRes.profile.target_exam || "FMGE Dec 2026");
        }
        if (ssoRes?.products) setSsoProducts(ssoRes.products);
        if (sessRes?.sessions) setSessions(sessRes.sessions);
        if (prefRes?.preferences) {
          setEmailNotif(Boolean(prefRes.preferences.email_notifications));
          setWhatsappNotif(Boolean(prefRes.preferences.whatsapp_notifications));
          setStudyReminders(Boolean(prefRes.preferences.study_reminders));
        }
      })
      .catch((err) => setError(err?.message || "Failed to load account settings."))
      .finally(() => setLoading(false));
  }, []);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setSavedMsg(null);
    try {
      const res = await authenticatedFetch("/api/fmge/auth/profile", {
        method: "PUT",
        body: JSON.stringify({
          full_name: fullName.trim(),
          medical_college: medicalCollege.trim(),
          country_of_study: country.trim(),
          target_exam: targetExam,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Profile update failed.");
      await refreshProfile();
      setSavedMsg("Profile updated in database.");
    } catch (err: any) {
      setError(err?.message || "Could not update profile.");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveNotifications = async (next: { email?: boolean; wa?: boolean; rem?: boolean }) => {
    const payload = {
      email_notifications: next.email ?? emailNotif,
      whatsapp_notifications: next.wa ?? whatsappNotif,
      study_reminders: next.rem ?? studyReminders,
    };
    try {
      const res = await authenticatedFetch("/api/fmge/notifications/preferences", {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      if (!res.ok) throw new Error("Failed to save notification preferences.");
      setSavedMsg("Notification preferences saved.");
    } catch (err: any) {
      setError(err?.message || "Failed to update notification preferences.");
    }
  };

  const revokeSession = async (sessionId: string) => {
    try {
      const res = await authenticatedFetch("/api/fmge/auth/revoke-session", {
        method: "POST",
        body: JSON.stringify({ session_id: sessionId }),
      });
      if (!res.ok) throw new Error("Could not revoke session.");
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
    } catch (err: any) {
      setError(err?.message || "Session revocation failed.");
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-5xl">
        <div>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Account &amp; Profile Settings</h1>
          <p className="text-xs text-slate-500">Manage your academic credentials, active sessions, and cross-product access.</p>
        </div>

        <div className="flex flex-wrap gap-2 border-b border-slate-200 dark:border-slate-800 pb-3">
          {[
            { id: "profile", label: "Academic Profile", icon: <User className="w-4 h-4" /> },
            { id: "sso", label: "Connected Products", icon: <ShieldCheck className="w-4 h-4" /> },
            { id: "sessions", label: "Device Sessions", icon: <Laptop className="w-4 h-4" /> },
            { id: "notifications", label: "Notifications", icon: <Bell className="w-4 h-4" /> },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`px-4 py-2 rounded-xl text-xs font-bold flex items-center gap-1.5 ${activeTab === tab.id
                  ? "bg-teal-600 text-white"
                  : "bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300"
                }`}
            >
              {tab.icon}
              <span>{tab.label}</span>
            </button>
          ))}
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {savedMsg && (
          <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-200 text-xs flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{savedMsg}</span>
          </div>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading profile...</div>
        ) : (
          <>
            {activeTab === "profile" && (
              <form
                onSubmit={handleSaveProfile}
                className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4 max-w-2xl text-xs"
              >
                <div>
                  <label className="block font-bold mb-1">Full Name</label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                  />
                </div>
                <div>
                  <label className="block font-bold mb-1">Email</label>
                  <input
                    type="email"
                    disabled
                    value={email}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-800 text-slate-500"
                  />
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block font-bold mb-1">Medical College</label>
                    <input
                      type="text"
                      value={medicalCollege}
                      onChange={(e) => setMedicalCollege(e.target.value)}
                      className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                    />
                  </div>
                  <div>
                    <label className="block font-bold mb-1">Country of Study</label>
                    <input
                      type="text"
                      value={country}
                      onChange={(e) => setCountry(e.target.value)}
                      className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                    />
                  </div>
                </div>
                <div>
                  <label className="block font-bold mb-1">Target Exam</label>
                  <input
                    type="text"
                    value={targetExam}
                    onChange={(e) => setTargetExam(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                  />
                </div>
                <button
                  type="submit"
                  disabled={saving}
                  className="px-6 py-2.5 bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white font-bold rounded-xl"
                >
                  {saving ? "Saving..." : "Save Changes"}
                </button>
              </form>
            )}

            {activeTab === "sso" && (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 max-w-4xl">
                {ssoProducts.map((prod) => (
                  <div
                    key={prod.id}
                    className={`glass-panel p-5 rounded-2xl border space-y-3 ${prod.active ? "border-teal-500/50" : "border-slate-200 dark:border-slate-800"
                      }`}
                  >
                    <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800">
                      {prod.active ? "Active Plan" : "Available"}
                    </span>
                    <h4 className="font-bold text-base text-slate-900 dark:text-white">{prod.name}</h4>
                    <p className="text-xs text-slate-500">{prod.description}</p>
                    <div className="text-xs font-bold text-teal-600">Plan: {prod.plan}</div>
                    <a
                      href={prod.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 text-xs font-bold text-teal-600 hover:underline"
                    >
                      <span>Open Platform</span>
                      <ExternalLink className="w-3 h-3" />
                    </a>
                  </div>
                ))}
              </div>
            )}

            {activeTab === "sessions" && (
              <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4 max-w-2xl">
                <h3 className="font-bold text-lg text-slate-900 dark:text-white">Active Device Sessions</h3>
                {sessions.length === 0 ? (
                  <div className="text-xs text-slate-500">No active device sessions recorded.</div>
                ) : (
                  <div className="space-y-3">
                    {sessions.map((sess) => (
                      <div
                        key={sess.id}
                        className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-4"
                      >
                        <div>
                          <h4 className="font-bold text-xs text-slate-900 dark:text-white truncate max-w-md">{sess.device}</h4>
                          <p className="text-[11px] text-slate-500">
                            {sess.location} • IP: {sess.ip_address}
                          </p>
                        </div>
                        <button
                          onClick={() => revokeSession(sess.id)}
                          className="text-xs font-bold text-rose-600 hover:underline shrink-0"
                        >
                          Revoke
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {activeTab === "notifications" && (
              <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4 max-w-xl text-xs">
                <h3 className="font-bold text-lg text-slate-900 dark:text-white">Notification Preferences</h3>
                <label className="flex items-center justify-between p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 cursor-pointer">
                  <span>Email Study Reminders &amp; Analytics</span>
                  <input
                    type="checkbox"
                    checked={emailNotif}
                    onChange={(e) => {
                      const val = e.target.checked;
                      setEmailNotif(val);
                      handleSaveNotifications({ email: val });
                    }}
                    className="w-4 h-4 accent-teal-600"
                  />
                </label>
                <label className="flex items-center justify-between p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 cursor-pointer">
                  <span>WhatsApp Daily Target Alerts</span>
                  <input
                    type="checkbox"
                    checked={whatsappNotif}
                    onChange={(e) => {
                      const val = e.target.checked;
                      setWhatsappNotif(val);
                      handleSaveNotifications({ wa: val });
                    }}
                    className="w-4 h-4 accent-teal-600"
                  />
                </label>
                <label className="flex items-center justify-between p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 cursor-pointer">
                  <span>AI Weak Area Revision Notifications</span>
                  <input
                    type="checkbox"
                    checked={studyReminders}
                    onChange={(e) => {
                      const val = e.target.checked;
                      setStudyReminders(val);
                      handleSaveNotifications({ rem: val });
                    }}
                    className="w-4 h-4 accent-teal-600"
                  />
                </label>
              </div>
            )}
          </>
        )}
      </div>
    </SidebarLayout>
  );
}
