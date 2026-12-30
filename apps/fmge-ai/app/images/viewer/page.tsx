"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { SidebarLayout } from "@/components/dashboard/SidebarLayout";
import { ZoomIn, ZoomOut, ArrowLeft, Layers, CheckCircle2, AlertCircle } from "lucide-react";
import { authenticatedFetch } from "@/lib/api";

function PACSViewerContent() {
  const searchParams = useSearchParams();
  const imageId = searchParams.get("id") || "img-101";

  const [imageData, setImageData] = useState<any>(null);
  const [zoomScale, setZoomScale] = useState(1);
  const [contrast, setContrast] = useState(100);
  const [showOverlay, setShowOverlay] = useState(false);

  const [label, setLabel] = useState("");
  const [boxX, setBoxX] = useState(25);
  const [boxY, setBoxY] = useState(20);
  const [boxW, setBoxW] = useState(40);
  const [boxH, setBoxH] = useState(45);

  const [annotationResult, setAnnotationResult] = useState<{
    accuracy_pct: number;
    iou_pct: number;
    feedback: string;
  } | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    authenticatedFetch(`/api/fmge/images/${encodeURIComponent(imageId)}`)
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Image case not found.");
        setImageData(data.image);
      })
      .catch((err) => setError(err?.message || "Failed to load PACS image."))
      .finally(() => setLoading(false));
  }, [imageId]);

  const handleSaveAnnotation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!imageData) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await authenticatedFetch(`/api/fmge/images/${encodeURIComponent(imageData.id)}/annotate`, {
        method: "POST",
        body: JSON.stringify({
          x: boxX,
          y: boxY,
          width: boxW,
          height: boxH,
          label: label.trim() || "Primary Finding",
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to grade annotation.");
      setAnnotationResult({
        accuracy_pct: data.accuracy_pct,
        iou_pct: data.iou_pct,
        feedback: data.feedback,
      });
      setShowOverlay(true);
    } catch (err: any) {
      setError(err?.message || "Annotation submission failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <SidebarLayout>
      <div className="space-y-6 max-w-7xl">
        <div className="glass-panel p-4 rounded-2xl border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Link href="/images" className="p-2 rounded-xl border border-slate-200 dark:border-slate-800 hover:text-teal-600">
              <ArrowLeft className="w-4 h-4" />
            </Link>
            <div>
              <h1 className="font-extrabold text-base text-slate-900 dark:text-white">
                {imageData?.title || "Educational PACS Workstation"}
              </h1>
              <p className="text-xs text-slate-500">
                {imageData ? `${imageData.domain} • ${imageData.modality}` : "Loading metadata..."}
              </p>
            </div>
          </div>

          <Link
            href="/images/compare"
            className="px-3.5 py-1.5 rounded-xl border border-slate-200 dark:border-slate-800 text-xs font-bold flex items-center gap-1"
          >
            <Layers className="w-4 h-4 text-teal-600" />
            <span>Compare Pair</span>
          </Link>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading || !imageData ? (
          <div className="text-xs text-slate-500">{loading ? "Loading image..." : "Image unavailable."}</div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            <div className="lg:col-span-7 glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
              <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-900 text-white text-xs">
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setZoomScale((s) => Math.min(s + 0.25, 2.5))}
                    className="p-1.5 rounded bg-slate-800 hover:bg-slate-700"
                  >
                    <ZoomIn className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setZoomScale((s) => Math.max(s - 0.25, 0.75))}
                    className="p-1.5 rounded bg-slate-800 hover:bg-slate-700"
                  >
                    <ZoomOut className="w-4 h-4" />
                  </button>
                </div>
                <div className="flex items-center gap-2">
                  <span>Contrast:</span>
                  <input
                    type="range"
                    min={60}
                    max={180}
                    value={contrast}
                    onChange={(e) => setContrast(Number(e.target.value))}
                  />
                </div>
              </div>

              <div className="relative overflow-hidden rounded-xl bg-slate-950 h-80 flex items-center justify-center">
                <img
                  src={imageData.image_url}
                  alt={imageData.title}
                  style={{
                    transform: `scale(${zoomScale})`,
                    filter: `contrast(${contrast}%)`,
                  }}
                  className="max-h-80 object-contain transition-transform"
                />
                <div
                  style={{
                    left: `${boxX}%`,
                    top: `${boxY}%`,
                    width: `${boxW}%`,
                    height: `${boxH}%`,
                  }}
                  className="absolute border-2 border-teal-400 bg-teal-400/10 pointer-events-none"
                />
                {showOverlay && imageData.target_box && (
                  <div
                    style={{
                      left: `${imageData.target_box.x}%`,
                      top: `${imageData.target_box.y}%`,
                      width: `${imageData.target_box.width}%`,
                      height: `${imageData.target_box.height}%`,
                    }}
                    className="absolute border-2 border-emerald-400 border-dashed pointer-events-none"
                  />
                )}
              </div>
            </div>

            <div className="lg:col-span-5 glass-panel p-6 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-5 text-xs">
              <form onSubmit={handleSaveAnnotation} className="space-y-3">
                <h3 className="font-extrabold text-sm text-slate-900 dark:text-white">Submit Lesion Localization</h3>
                <div>
                  <label className="block font-bold mb-1">Diagnostic Finding Label</label>
                  <input
                    type="text"
                    required
                    value={label}
                    onChange={(e) => setLabel(e.target.value)}
                    placeholder="e.g. Right Tension Pneumothorax"
                    className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <label className="block">
                    <span className="font-bold">Box X (%)</span>
                    <input
                      type="number"
                      min={0}
                      max={95}
                      value={boxX}
                      onChange={(e) => setBoxX(Number(e.target.value))}
                      className="w-full mt-1 px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                    />
                  </label>
                  <label className="block">
                    <span className="font-bold">Box Y (%)</span>
                    <input
                      type="number"
                      min={0}
                      max={95}
                      value={boxY}
                      onChange={(e) => setBoxY(Number(e.target.value))}
                      className="w-full mt-1 px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                    />
                  </label>
                </div>
                <button
                  type="submit"
                  disabled={submitting}
                  className="w-full py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white font-bold"
                >
                  {submitting ? "Evaluating IoU..." : "Submit & Grade Localization"}
                </button>
              </form>

              {annotationResult && (
                <div className="p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 space-y-1.5">
                  <div className="font-bold text-emerald-700 dark:text-emerald-300 flex items-center gap-1.5">
                    <CheckCircle2 className="w-4 h-4" />
                    <span>
                      Accuracy: {annotationResult.accuracy_pct}% (IoU {annotationResult.iou_pct}%)
                    </span>
                  </div>
                  <p className="text-slate-600 dark:text-slate-300">{annotationResult.feedback}</p>
                </div>
              )}

              {imageData.visual_findings?.summary && (
                <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-1.5">
                  <div className="font-bold text-slate-900 dark:text-white">Reference Radiologic Findings</div>
                  <p className="text-slate-600 dark:text-slate-300">{imageData.visual_findings.summary}</p>
                  {imageData.visual_findings.fmge_tip && (
                    <p className="text-teal-600 font-semibold">{imageData.visual_findings.fmge_tip}</p>
                  )}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </SidebarLayout>
  );
}

export default function PACSViewerPage() {
  return (
    <Suspense fallback={<div className="p-8 text-xs text-slate-500">Loading PACS Viewer...</div>}>
      <PACSViewerContent />
    </Suspense>
  );
}
