"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { MessageSquare, Send, CheckCheck, Settings, X, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function NotificationsInboxPage() {
  const [notifications, setNotifications] = useState<any[]>([]);
  const [activeCategory, setActiveCategory] = useState("All");
  const [showPreferences, setShowPreferences] = useState(false);
  const [prefs, setPrefs] = useState({
    email_notifications: true,
    whatsapp_notifications: true,
    study_reminders: true,
    ai_notifications: true,
  });
  const [quickReplyText, setQuickReplyText] = useState("");
  const [replyTicket, setReplyTicket] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = () => {
    Promise.all([
      authenticatedFetch("/api/fmge/notifications/list").then((r) => r.json()),
      authenticatedFetch("/api/fmge/notifications/preferences").then((r) => r.json()),
    ])
      .then(([notifData, prefData]) => {
        if (notifData?.success) setNotifications(notifData.notifications || []);
        if (prefData?.preferences) setPrefs(prefData.preferences);
      })
      .catch((err) => setError(err?.message || "Failed to load notifications."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleMarkAllRead = async () => {
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/notifications/mark-all-read", { method: "POST" });
      if (!res.ok) throw new Error("Failed to mark all as read.");
      setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
    } catch (err: any) {
      setError(err?.message || "Action failed.");
    }
  };

  const handleSavePrefs = async () => {
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/notifications/preferences", {
        method: "PUT",
        body: JSON.stringify(prefs),
      });
      if (!res.ok) throw new Error("Failed to save notification preferences.");
      setShowPreferences(false);
    } catch (err: any) {
      setError(err?.message || "Could not save preferences.");
    }
  };

  const handleSendQuickReply = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!quickReplyText.trim()) return;
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/notifications/quick-reply", {
        method: "POST",
        body: JSON.stringify({ message: quickReplyText.trim() }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Reply failed.");
      setReplyTicket(data.ticket_id);
      setQuickReplyText("");
    } catch (err: any) {
      setError(err?.message || "Could not submit reply.");
    }
  };

  const unreadCount = notifications.filter((n) => !n.read).length;

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-7xl">
        <div className="glass-panel p-8 rounded-3xl border border-teal-200 dark:border-slate-800 bg-gradient-to-r from-teal-900 via-slate-900 to-slate-950 text-white flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
          <div className="space-y-2">
            <span className="text-xs font-bold text-teal-300 bg-teal-950 px-3 py-1 rounded-full border border-teal-800">
              Communication Center ({unreadCount} Unread)
            </span>
            <h1 className="text-3xl font-extrabold">Smart Notifications &amp; Inbox</h1>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={handleMarkAllRead}
              className="px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 text-white text-xs font-bold flex items-center gap-1.5"
            >
              <CheckCheck className="w-4 h-4 text-teal-300" />
              <span>Mark All Read</span>
            </button>
            <button onClick={() => setShowPreferences(true)} className="p-2.5 rounded-xl bg-white/10 hover:bg-white/20">
              <Settings className="w-4 h-4" />
            </button>
          </div>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <div className="lg:col-span-8 space-y-4">
            <div className="flex gap-2 overflow-x-auto pb-2">
              {["All", "AI Intervention", "Faculty Message", "Study Reminder", "Institution Announcement"].map((cat) => (
                <button
                  key={cat}
                  onClick={() => setActiveCategory(cat)}
                  className={`px-3.5 py-2 rounded-xl text-xs font-bold whitespace-nowrap ${
                    activeCategory === cat ? "bg-teal-600 text-white" : "bg-white dark:bg-slate-900 border border-slate-200"
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>

            {loading ? (
              <div className="text-xs text-slate-500">Loading inbox...</div>
            ) : notifications.length === 0 ? (
              <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 text-xs text-slate-500">
                Your notification inbox is empty.
              </div>
            ) : (
              notifications
                .filter((n) => activeCategory === "All" || n.category === activeCategory)
                .map((n) => (
                  <div key={n.id} className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-2 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-teal-600">{n.category}</span>
                      <span className="text-slate-400">{n.priority}</span>
                    </div>
                    <h4 className="font-extrabold text-sm">{n.title}</h4>
                    <p className="text-slate-600 dark:text-slate-300">{n.body}</p>
                    {n.action_url && (
                      <Link href={n.action_url} className="inline-block font-bold text-teal-600 hover:underline">
                        Open Resource &rarr;
                      </Link>
                    )}
                  </div>
                ))
            )}
          </div>

          <div className="lg:col-span-4 glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div className="flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-teal-600" />
              <h3 className="font-bold text-xs">Message Academic Faculty</h3>
            </div>
            {replyTicket && (
              <div className="p-3 rounded-xl bg-emerald-50 text-xs text-emerald-800 font-bold">
                Message recorded under Ticket {replyTicket}.
              </div>
            )}
            <form onSubmit={handleSendQuickReply} className="space-y-3">
              <textarea
                rows={3}
                value={quickReplyText}
                onChange={(e) => setQuickReplyText(e.target.value)}
                placeholder="Write a message to faculty or support..."
                className="w-full p-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs"
              />
              <button type="submit" className="w-full py-2.5 rounded-xl bg-teal-600 text-white font-bold text-xs flex items-center justify-center gap-1.5">
                <Send className="w-3.5 h-3.5" />
                <span>Send Message</span>
              </button>
            </form>
          </div>
        </div>
      </div>

      {showPreferences && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-md w-full p-6 space-y-5 text-white text-xs">
            <div className="flex justify-between items-center pb-2 border-b border-slate-800">
              <h3 className="font-extrabold text-base">Notification Preferences</h3>
              <button onClick={() => setShowPreferences(false)}>
                <X className="w-5 h-5" />
              </button>
            </div>
            <label className="flex justify-between p-3 rounded-xl bg-slate-950 border border-slate-800">
              <span>Email Notifications</span>
              <input
                type="checkbox"
                checked={prefs.email_notifications}
                onChange={(e) => setPrefs((p) => ({ ...p, email_notifications: e.target.checked }))}
              />
            </label>
            <label className="flex justify-between p-3 rounded-xl bg-slate-950 border border-slate-800">
              <span>WhatsApp Reminders</span>
              <input
                type="checkbox"
                checked={prefs.whatsapp_notifications}
                onChange={(e) => setPrefs((p) => ({ ...p, whatsapp_notifications: e.target.checked }))}
              />
            </label>
            <button onClick={handleSavePrefs} className="w-full py-3 rounded-xl bg-teal-600 font-bold">
              Save Preferences
            </button>
          </div>
        </div>
      )}
    </SidebarLayout>
  );
}
