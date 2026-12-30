"use client";

import React, { useEffect, useState } from "react";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { Plus, Trash2, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

interface NoteItem {
  id: string;
  title: string;
  content: string;
  subject: string;
  is_pinned: boolean;
}

export default function NotesPage() {
  const [notes, setNotes] = useState<NoteItem[]>([]);
  const [title, setTitle] = useState("");
  const [subject, setSubject] = useState("General Medicine");
  const [content, setContent] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/dashboard/notes")
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to load notes.");
        setNotes(data.notes || []);
      })
      .catch((err) => setError(err?.message || "Could not load notes."))
      .finally(() => setLoading(false));
  }, []);

  const handleCreateNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !content.trim()) return;
    setSaving(true);
    setError(null);
    try {
      const res = await authenticatedFetch("/api/fmge/dashboard/notes", {
        method: "POST",
        body: JSON.stringify({
          title: title.trim(),
          subject: subject.trim() || "General Medicine",
          content: content.trim(),
          tags: [],
          is_pinned: false,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to create note.");
      setNotes((prev) => [data.note, ...prev]);
      setTitle("");
      setContent("");
    } catch (err: any) {
      setError(err?.message || "Could not save note.");
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteNote = async (noteId: string) => {
    setError(null);
    try {
      const res = await authenticatedFetch(`/api/fmge/dashboard/notes/${encodeURIComponent(noteId)}`, {
        method: "DELETE",
      });
      if (!res.ok) throw new Error("Failed to delete note.");
      setNotes((prev) => prev.filter((n) => n.id !== noteId));
    } catch (err: any) {
      setError(err?.message || "Delete failed.");
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-6 max-w-5xl">
        <div>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Personal Medical Notes</h1>
          <p className="text-xs text-slate-500">Create and manage persisted study notes by FMGE subject.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleCreateNote} className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4 text-xs">
          <h3 className="font-extrabold text-sm">Create New Revision Note</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Note title (e.g. Digoxin Toxicity Triad)"
              className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
            />
            <input
              type="text"
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              placeholder="Subject (e.g. Pharmacology)"
              className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
            />
          </div>
          <textarea
            rows={4}
            required
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Write high-yield summary points..."
            className="w-full px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
          />
          <button
            type="submit"
            disabled={saving}
            className="px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white font-bold flex items-center gap-1.5"
          >
            <Plus className="w-4 h-4" />
            <span>{saving ? "Saving Note..." : "Save Note"}</span>
          </button>
        </form>

        {loading ? (
          <div className="text-xs text-slate-500">Loading notes...</div>
        ) : notes.length === 0 ? (
          <div className="text-xs text-slate-500">No notes saved yet. Add your first note above.</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {notes.map((n) => (
              <div key={n.id} className="glass-panel p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="text-[10px] font-bold text-teal-600 bg-teal-50 dark:bg-teal-950 px-2 py-0.5 rounded">
                      {n.subject}
                    </span>
                    <h4 className="font-extrabold text-sm text-slate-900 dark:text-white mt-1">{n.title}</h4>
                  </div>
                  <button onClick={() => handleDeleteNote(n.id)} className="text-slate-400 hover:text-rose-600 p-1">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-300 whitespace-pre-line">{n.content}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </SidebarLayout>
  );
}
