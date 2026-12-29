import React from "react";
import { ExternalLink, FileSearch, X } from "lucide-react";
import { api } from "../api/client";
import type { CitationOut } from "../types/api";

interface SourceInspectorPanelProps {
  citation: CitationOut | null;
  onClose: () => void;
}

export const SourceInspectorPanel: React.FC<SourceInspectorPanelProps> = ({
  citation,
  onClose,
}) => {
  if (!citation) {
    return (
      <div className="flex h-full flex-col items-center justify-center rounded-xl border border-slate-200 bg-white p-6 text-center shadow-sm">
        <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-slate-100 text-slate-400">
          <FileSearch className="h-5 w-5" />
        </div>
        <h3 className="text-sm font-semibold text-slate-900">Source Citations Panel</h3>
        <p className="mt-1 max-w-xs text-xs text-slate-500">
          Click any citation badge (e.g. [1], Page 2) in an AI response to inspect the exact
          supporting excerpt and rendered PDF page.
        </p>
      </div>
    );
  }

  const imgUrl = api.pageImageUrl(citation.document_id, citation.page_number);

  return (
    <div className="flex h-full flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="flex items-center justify-between border-b border-slate-200 bg-navy-900 px-4 py-3 text-white">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <span className="rounded bg-accent-600 px-1.5 py-0.5 text-[10px] font-semibold">
              [{citation.citation_id}]
            </span>
            <span className="truncate text-xs font-semibold">{citation.document_name}</span>
          </div>
          <div className="mt-0.5 text-[11px] text-slate-300">
            Page {citation.page_number} · Relevance {(citation.score * 100).toFixed(0)}%
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close source inspector"
          className="rounded p-1 text-slate-300 hover:bg-navy-800 hover:text-white"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        <div>
          <div className="mb-1.5 flex items-center justify-between">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Retrieved Evidence
            </span>
            <span className="text-[11px] text-slate-400">
              Dense {(citation.semantic_score * 100).toFixed(0)}% · BM25{" "}
              {(citation.keyword_score * 100).toFixed(0)}%
            </span>
          </div>
          <blockquote className="rounded-lg border-l-4 border-accent-600 bg-accent-50/50 p-3 text-xs leading-relaxed text-slate-800">
            {citation.excerpt}
          </blockquote>
        </div>

        <div>
          <div className="mb-1.5 flex items-center justify-between">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              PDF Page {citation.page_number} Preview
            </span>
            <a
              href={imgUrl}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-[11px] font-medium text-accent-600 hover:underline"
            >
              Open full image
              <ExternalLink className="h-3 w-3" />
            </a>
          </div>
          <div className="overflow-hidden rounded-lg border border-slate-200 bg-slate-100">
            <img
              src={imgUrl}
              alt={`${citation.document_name} page ${citation.page_number}`}
              className="w-full object-contain"
            />
          </div>
        </div>
      </div>
    </div>
  );
};
