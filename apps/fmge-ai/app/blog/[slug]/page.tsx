import React from "react";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, Calendar, Clock, User } from "lucide-react";

export const dynamic = "force-dynamic";

export default async function BlogPostPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const apiBase = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/+$/, "");

  let post: any = null;
  let error: string | null = null;

  try {
    const res = await fetch(`${apiBase}/api/fmge/blog/${encodeURIComponent(slug)}`, { cache: "no-store" });
    if (res.status === 404) {
      notFound();
    }
    if (!res.ok) {
      error = `Could not load article (HTTP ${res.status}).`;
    } else {
      const data = await res.json();
      post = data.post;
    }
  } catch (e: any) {
    error = e?.message || "Unable to reach FMGE blog backend.";
  }

  if (error || !post) {
    return (
      <div className="pt-32 pb-20 max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 space-y-6">
        <Link href="/blog" className="inline-flex items-center gap-1.5 text-xs font-bold text-teal-600">
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Blog Catalog</span>
        </Link>
        <div className="p-6 rounded-2xl border border-rose-300 bg-rose-50 text-rose-800 text-sm">
          {error || "Article unavailable."}
        </div>
      </div>
    );
  }

  return (
    <div className="pt-32 pb-20 max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
      <Link
        href="/blog"
        className="inline-flex items-center gap-1.5 text-xs font-bold text-teal-600 dark:text-teal-400 hover:text-teal-700 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" />
        <span>Back to Blog Catalog</span>
      </Link>

      <div className="space-y-4">
        <span className="bg-teal-100 dark:bg-teal-950 text-teal-800 dark:text-teal-300 text-xs font-bold uppercase px-3 py-1 rounded-full border border-teal-200 dark:border-teal-800">
          {post.category}
        </span>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-slate-900 dark:text-white leading-tight">
          {post.title}
        </h1>

        <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500 border-y border-slate-200 dark:border-slate-800 py-3">
          <span className="flex items-center gap-1">
            <User className="w-4 h-4 text-teal-600" /> {post.author}
          </span>
          <span className="flex items-center gap-1">
            <Calendar className="w-4 h-4" /> {post.published_at}
          </span>
          <span className="flex items-center gap-1">
            <Clock className="w-4 h-4" /> {post.read_time}
          </span>
        </div>
      </div>

      {post.image && (
        <div className="rounded-2xl overflow-hidden shadow-xl border border-slate-200 dark:border-slate-800">
          <img src={post.image} alt={post.title} className="w-full h-80 object-cover" />
        </div>
      )}

      <div className="prose dark:prose-invert max-w-none text-slate-700 dark:text-slate-300 text-sm leading-relaxed whitespace-pre-line">
        {post.content}
      </div>
    </div>
  );
}
