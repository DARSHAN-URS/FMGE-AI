import React from "react";
import Link from "next/link";
import { Clock, Calendar, ArrowRight, AlertCircle } from "lucide-react";

export const dynamic = "force-dynamic";

interface BlogPostSummary {
  slug: string;
  title: string;
  category: string;
  author: string;
  published_at: string;
  read_time: string;
  summary: string;
  image?: string;
}

export default async function BlogCatalogPage() {
  const apiBase = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/+$/, "");
  let posts: BlogPostSummary[] = [];
  let error: string | null = null;

  try {
    const res = await fetch(`${apiBase}/api/fmge/blog`, { cache: "no-store" });
    if (!res.ok) {
      error = `Blog service returned HTTP ${res.status}.`;
    } else {
      const data = await res.json();
      posts = data.posts || [];
    }
  } catch (e: any) {
    error = e?.message || "Unable to connect to the FMGE blog API.";
  }

  return (
    <div className="pt-32 pb-20 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-12">
      <div className="text-center max-w-3xl mx-auto space-y-4">
        <span className="text-xs font-bold uppercase tracking-wider text-teal-600 dark:text-teal-400 bg-teal-50 dark:bg-teal-950 px-3 py-1 rounded-full border border-teal-200 dark:border-teal-800">
          NBE Exam Intelligence
        </span>
        <h1 className="text-4xl font-extrabold text-slate-900 dark:text-white">
          FMGE &amp; NExT <span className="gradient-text">High-Yield Medical Blog</span>
        </h1>
        <p className="text-slate-600 dark:text-slate-300 text-base">
          Exam strategies, medical mnemonics, NMC policy updates, and IBQ analysis by senior medical faculty.
        </p>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {!error && posts.length === 0 ? (
        <div className="p-8 rounded-2xl border border-slate-200 dark:border-slate-800 text-center text-sm text-slate-500">
          No published blog posts found.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {posts.map((post) => (
            <article
              key={post.slug}
              className="glass-panel rounded-2xl overflow-hidden border border-slate-200 dark:border-slate-800 flex flex-col justify-between hover:shadow-xl transition-shadow group"
            >
              <div>
                <div className="h-48 overflow-hidden relative bg-slate-900">
                  {post.image && (
                    <img
                      src={post.image}
                      alt={post.title}
                      className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                    />
                  )}
                  <span className="absolute top-3 left-3 bg-teal-600 text-white text-[10px] font-bold uppercase px-2.5 py-1 rounded">
                    {post.category}
                  </span>
                </div>

                <div className="p-6 space-y-3">
                  <div className="flex items-center gap-3 text-xs text-slate-400 font-medium">
                    <span className="flex items-center gap-1">
                      <Calendar className="w-3.5 h-3.5" /> {post.published_at}
                    </span>
                    <span className="flex items-center gap-1">
                      <Clock className="w-3.5 h-3.5" /> {post.read_time}
                    </span>
                  </div>
                  <h3 className="font-bold text-lg text-slate-900 dark:text-white group-hover:text-teal-600 transition-colors leading-snug">
                    {post.title}
                  </h3>
                  <p className="text-xs text-slate-600 dark:text-slate-300 line-clamp-3 leading-relaxed">
                    {post.summary}
                  </p>
                </div>
              </div>

              <div className="p-6 pt-0">
                <Link
                  href={`/blog/${post.slug}`}
                  className="inline-flex items-center gap-1.5 text-xs font-bold text-teal-600 dark:text-teal-400 hover:text-teal-700 transition-colors"
                >
                  <span>Read Full Article</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
