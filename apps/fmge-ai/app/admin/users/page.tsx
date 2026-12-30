"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ArrowLeft, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

export default function UserDirectoryManagementPage() {
  const [users, setUsers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch("/api/fmge/admin/users")
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to load users.");
        setUsers(data.users || []);
      })
      .catch((err) => setError(err?.message || "Could not load user directory."))
      .finally(() => setLoading(false));
  }, []);

  const toggleUserStatus = async (userId: string) => {
    setError(null);
    try {
      const res = await authenticatedFetch(`/api/fmge/admin/users/${encodeURIComponent(userId)}/suspend`, {
        method: "POST",
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to toggle suspension.");
      setUsers((prev) =>
        prev.map((u) => (u.id === userId ? { ...u, is_suspended: data.is_suspended } : u))
      );
    } catch (err: any) {
      setError(err?.message || "Action failed.");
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
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">User Directory &amp; Roles</h1>
          <p className="text-xs text-slate-500">Live FMGE user directory backed by PostgreSQL.</p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800">
          {loading ? (
            <div className="text-xs text-slate-500">Loading users...</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-100 dark:bg-slate-900 text-slate-500 font-bold uppercase text-[10px]">
                  <tr>
                    <th className="p-3">User Name</th>
                    <th className="p-3">Email Address</th>
                    <th className="p-3">Role</th>
                    <th className="p-3">Status</th>
                    <th className="p-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td className="p-3 font-bold">{u.full_name}</td>
                      <td className="p-3 font-mono text-slate-500">{u.email}</td>
                      <td className="p-3 font-bold text-teal-600">{u.role}</td>
                      <td className="p-3">
                        <span
                          className={`px-2 py-0.5 rounded font-bold text-[10px] ${
                            !u.is_suspended ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-800"
                          }`}
                        >
                          {u.is_suspended ? "SUSPENDED" : "ACTIVE"}
                        </span>
                      </td>
                      <td className="p-3 text-right">
                        <button
                          onClick={() => toggleUserStatus(u.id)}
                          className="px-3 py-1 rounded-lg bg-slate-200 dark:bg-slate-800 font-bold text-[11px]"
                        >
                          {u.is_suspended ? "Activate" : "Suspend"}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </SidebarLayout>
  );
}
