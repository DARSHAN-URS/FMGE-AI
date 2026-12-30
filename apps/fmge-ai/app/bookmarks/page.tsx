"use client";

import React, { useEffect, useState } from "react";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { Bookmark, Trash2, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

interface BookmarkItem {
  id: string;
  item_id: string;
  item_type: string;
  title: string;
  subject: string;
  created_at: string | null;
}

export default function BookmarksPage() {
  const [bookmarks, setBookmarks] = useState<BookmarkItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/dashboard/bookmarks")
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to load bookmarks.");
        setBookmarks(data.bookmarks || []);
      })
      .catch((err) => setError(err?.message || "Could not load bookmarks."))
      .finally(() => setLoading(false));
  }, []);

  const deleteBookmark = async (id: string) => {
    setError(null);
    try {
      const res = await authenticatedFetch(`/api/fmge/dashboard/bookmarks/${encodeURIComponent(id)}`, {
        method: "DELETE",
      });
      if (!res.ok) throw new Error("Failed to remove bookmark.");
      setBookmarks((prev) => prev.filter((b) => b.id !== id));
    } catch (err: any) {
      setError(err?.message || "Delete bookmark failed.");
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-8 max-w-4xl">
        <div>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Bookmarked Items</h1>
          <p className="text-xs text-slate-500">Access saved QBank items and high-yield vignettes from your database.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading ? (
          <div className="text-xs text-slate-500">Loading bookmarks...</div>
        ) : bookmarks.length === 0 ? (
          <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 text-xs text-slate-500">
            No bookmarks saved yet. Bookmark any MCQ while practicing in the QBank.
          </div>
        ) : (
          <div className="space-y-3">
            {bookmarks.map((bm) => (
              <div
                key={bm.id}
                className="glass-panel p-4 rounded-xl border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-4"
              >
                <div className="flex items-center gap-3">
                  <Bookmark className="w-4 h-4 text-teal-600 shrink-0" />
                  <div>
                    <h4 className="font-bold text-xs text-slate-900 dark:text-white">{bm.title}</h4>
                    <p className="text-[11px] text-slate-500">
                      {bm.subject} • {bm.item_type}
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => deleteBookmark(bm.id)}
                  className="text-slate-400 hover:text-rose-600 p-1"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </SidebarLayout>
  );
}
