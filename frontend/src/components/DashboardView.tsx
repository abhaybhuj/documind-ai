import React from "react";
import {
  ArrowRight,
  BookOpenCheck,
  Database,
  FileText,
  Layers,
  MessageSquare,
} from "lucide-react";
import type { AnalyticsOut, DocumentOut } from "../types/api";
import { UploadDropzone } from "./UploadDropzone";

interface DashboardViewProps {
  analytics: AnalyticsOut | null;
  documents: DocumentOut[];
  isUploading: boolean;
  onUpload: (files: File[]) => Promise<void>;
  onLoadSamples: () => Promise<void>;
  onOpenChat: () => void;
  onOpenLibrary: () => void;
}

export const DashboardView: React.FC<DashboardViewProps> = ({
  analytics,
  documents,
  isUploading,
  onUpload,
  onLoadSamples,
  onOpenChat,
  onOpenLibrary,
}) => {
  const kpis = [
    {
      label: "Indexed Documents",
      value: analytics?.ready_documents ?? 0,
      sub: `${analytics?.total_documents ?? 0} total uploaded`,
      icon: <FileText className="h-5 w-5 text-accent-600" />,
    },
    {
      label: "Extracted Pages",
      value: analytics?.total_pages ?? 0,
      sub: `${(analytics?.total_words ?? 0).toLocaleString()} words`,
      icon: <BookOpenCheck className="h-5 w-5 text-accent-600" />,
    },
    {
      label: "Vector Chunks",
      value: analytics?.total_chunks ?? 0,
      sub: "FAISS + BM25 hybrid",
      icon: <Layers className="h-5 w-5 text-accent-600" />,
    },
    {
      label: "Grounded Queries",
      value: analytics?.grounded_queries ?? 0,
      sub: `${analytics?.abstained_queries ?? 0} abstained safely`,
      icon: <Database className="h-5 w-5 text-accent-600" />,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">
            Document Intelligence Overview
          </h1>
          <p className="mt-0.5 text-sm text-slate-500">
            Upload PDFs, inspect page-level extractions, and ask evidence-grounded questions.
          </p>
        </div>
        <button
          type="button"
          onClick={onOpenChat}
          className="inline-flex items-center gap-2 rounded-lg bg-accent-600 px-4 py-2 text-xs font-medium text-white shadow-sm transition hover:bg-accent-700"
        >
          <MessageSquare className="h-4 w-4" />
          Open AI Workspace
          <ArrowRight className="h-3.5 w-3.5" />
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {kpis.map((kpi) => (
          <div
            key={kpi.label}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-500">{kpi.label}</span>
              <div className="rounded-lg bg-accent-50 p-2">{kpi.icon}</div>
            </div>
            <div className="mt-3 text-2xl font-semibold text-slate-900">{kpi.value}</div>
            <div className="mt-1 text-xs text-slate-500">{kpi.sub}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <UploadDropzone
            onUpload={onUpload}
            onLoadSamples={onLoadSamples}
            isUploading={isUploading}
          />
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Recent Documents</h2>
            <button
              type="button"
              onClick={onOpenLibrary}
              className="text-xs font-medium text-accent-600 hover:underline"
            >
              View all
            </button>
          </div>
          <div className="mt-4 space-y-3">
            {documents.length === 0 ? (
              <p className="text-xs text-slate-500">
                No documents uploaded yet. Upload a PDF or click &ldquo;Load Sample PDFs&rdquo;.
              </p>
            ) : (
              documents.slice(0, 5).map((doc) => (
                <div
                  key={doc.id}
                  className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 px-3 py-2.5"
                >
                  <div className="min-w-0 pr-2">
                    <div className="truncate text-xs font-medium text-slate-900">
                      {doc.original_filename}
                    </div>
                    <div className="text-[11px] text-slate-500">
                      {doc.page_count} pages · {doc.chunk_count} chunks
                    </div>
                  </div>
                  <span
                    className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-medium ${
                      doc.status === "ready"
                        ? "bg-emerald-50 text-emerald-700"
                        : doc.status === "failed"
                          ? "bg-red-50 text-red-700"
                          : "bg-amber-50 text-amber-700"
                    }`}
                  >
                    {doc.status}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
