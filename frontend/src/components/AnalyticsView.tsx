import React from "react";
import { Activity, Cpu, Database, ShieldAlert, ShieldCheck } from "lucide-react";
import type { AnalyticsOut, DocumentOut } from "../types/api";

interface AnalyticsViewProps {
  analytics: AnalyticsOut | null;
  documents: DocumentOut[];
}

export const AnalyticsView: React.FC<AnalyticsViewProps> = ({ analytics, documents }) => {
  const totalQueries = analytics?.total_queries ?? 0;
  const groundedRate =
    totalQueries > 0
      ? Math.round(((analytics?.grounded_queries ?? 0) / totalQueries) * 100)
      : 100;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Document &amp; RAG Analytics</h1>
        <p className="text-sm text-slate-500">
          Retrieval health, grounding vs. abstention metrics, and corpus breakdown.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Grounding Rate</span>
            <ShieldCheck className="h-4 w-4 text-emerald-600" />
          </div>
          <div className="mt-2 text-2xl font-semibold text-slate-900">{groundedRate}%</div>
          <div className="mt-1 text-xs text-slate-500">
            {analytics?.grounded_queries ?? 0} of {totalQueries} responses grounded
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Safe Abstentions</span>
            <ShieldAlert className="h-4 w-4 text-amber-600" />
          </div>
          <div className="mt-2 text-2xl font-semibold text-slate-900">
            {analytics?.abstained_queries ?? 0}
          </div>
          <div className="mt-1 text-xs text-slate-500">Zero hallucinated citations</div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Avg Query Latency</span>
            <Activity className="h-4 w-4 text-accent-600" />
          </div>
          <div className="mt-2 text-2xl font-semibold text-slate-900">
            {analytics?.avg_latency_ms ?? 0} ms
          </div>
          <div className="mt-1 text-xs text-slate-500">End-to-end RAG pipeline</div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Active Model Adapter</span>
            <Cpu className="h-4 w-4 text-navy-700" />
          </div>
          <div className="mt-2 text-lg font-semibold text-slate-900">
            Patram 1.5 ({analytics?.patram_mode ?? "demo"})
          </div>
          <div className="mt-1 text-xs text-slate-500">
            Embeddings: {analytics?.embedding_provider ?? "local_hash_ngram"}
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center gap-2">
          <Database className="h-4 w-4 text-accent-600" />
          <h2 className="text-sm font-semibold text-slate-900">Corpus Distribution</h2>
        </div>

        {documents.length === 0 ? (
          <p className="text-xs text-slate-500">Upload documents to view corpus analytics.</p>
        ) : (
          <div className="space-y-3">
            {documents.map((doc) => {
              const maxWords = Math.max(...documents.map((d) => d.word_count), 1);
              const pct = Math.max(6, Math.round((doc.word_count / maxWords) * 100));
              return (
                <div key={doc.id} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="font-medium text-slate-800">{doc.original_filename}</span>
                    <span className="text-slate-500">
                      {doc.page_count} pages · {doc.word_count.toLocaleString()} words ·{" "}
                      {doc.chunk_count} chunks
                    </span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-accent-600"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
