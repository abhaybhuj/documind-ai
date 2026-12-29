import React, { useState } from "react";
import { FileText, Search, Sparkles, Trash2, X } from "lucide-react";
import { api } from "../api/client";
import type { DocumentOut, DocumentSummaryOut } from "../types/api";

interface DocumentLibraryViewProps {
  documents: DocumentOut[];
  onDelete: (id: string) => Promise<void>;
  onAskDocument: (docId: string) => void;
}

export const DocumentLibraryView: React.FC<DocumentLibraryViewProps> = ({
  documents,
  onDelete,
  onAskDocument,
}) => {
  const [search, setSearch] = useState("");
  const [summaryModal, setSummaryModal] = useState<DocumentSummaryOut | null>(null);
  const [loadingSummaryId, setLoadingSummaryId] = useState<string | null>(null);

  const filtered = documents.filter((d) =>
    d.original_filename.toLowerCase().includes(search.toLowerCase()) ||
    d.title.toLowerCase().includes(search.toLowerCase())
  );

  const handleOpenSummary = async (docId: string) => {
    setLoadingSummaryId(docId);
    try {
      const data = await api.getDocumentSummary(docId);
      setSummaryModal(data);
    } finally {
      setLoadingSummaryId(null);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Document Library</h1>
          <p className="text-sm text-slate-500">
            Manage indexed PDFs, inspect automated summaries, or launch targeted Q&amp;A.
          </p>
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter documents..."
            className="w-full rounded-lg border border-slate-200 bg-white py-2 pl-9 pr-3 text-xs text-slate-900 focus:border-accent-500 focus:outline-none"
          />
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
          No matching documents found.
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="w-full border-collapse text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-3">Document</th>
                <th className="px-4 py-3">Pages</th>
                <th className="px-4 py-3">Words</th>
                <th className="px-4 py-3">Chunks</th>
                <th className="px-4 py-3">Size</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.map((doc) => (
                <tr key={doc.id} className="hover:bg-slate-50/70">
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2.5">
                      <FileText className="h-4 w-4 shrink-0 text-accent-600" />
                      <div>
                        <div className="font-medium text-slate-900">{doc.original_filename}</div>
                        {doc.author && (
                          <div className="text-[11px] text-slate-400">By {doc.author}</div>
                        )}
                      </div>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{doc.page_count}</td>
                  <td className="px-4 py-3 text-slate-600">{doc.word_count.toLocaleString()}</td>
                  <td className="px-4 py-3 text-slate-600">{doc.chunk_count}</td>
                  <td className="px-4 py-3 text-slate-600">
                    {(doc.file_size_bytes / 1024).toFixed(1)} KB
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${
                        doc.status === "ready"
                          ? "bg-emerald-50 text-emerald-700"
                          : doc.status === "failed"
                            ? "bg-red-50 text-red-700"
                            : "bg-amber-50 text-amber-700"
                      }`}
                    >
                      {doc.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => void handleOpenSummary(doc.id)}
                        disabled={loadingSummaryId === doc.id}
                        className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-100"
                      >
                        <Sparkles className="h-3 w-3 text-accent-600" />
                        {loadingSummaryId === doc.id ? "Loading..." : "Summary"}
                      </button>
                      <button
                        type="button"
                        onClick={() => onAskDocument(doc.id)}
                        className="rounded-md bg-navy-900 px-2.5 py-1 text-[11px] font-medium text-white hover:bg-navy-800"
                      >
                        Ask AI
                      </button>
                      <button
                        type="button"
                        onClick={() => void onDelete(doc.id)}
                        aria-label={`Delete ${doc.original_filename}`}
                        className="rounded-md p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {summaryModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4">
          <div className="w-full max-w-lg rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
            <div className="flex items-start justify-between gap-4">
              <div>
                <h3 className="text-base font-semibold text-slate-900">
                  {summaryModal.filename}
                </h3>
                <p className="text-xs text-slate-500">
                  {summaryModal.page_count} pages · {summaryModal.word_count.toLocaleString()} words ·{" "}
                  {summaryModal.model_used}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setSummaryModal(null)}
                className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="mt-4 rounded-lg bg-slate-50 p-4 text-xs leading-relaxed text-slate-700">
              {summaryModal.summary}
            </div>
            {summaryModal.key_points.length > 0 && (
              <div className="mt-4">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Page Highlights
                </h4>
                <ul className="mt-2 space-y-2 text-xs text-slate-700">
                  {summaryModal.key_points.map((pt, i) => (
                    <li key={i} className="rounded border border-slate-100 bg-white p-2.5">
                      {pt}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
