import React, { useState } from "react";
import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  Filter,
  Loader2,
  Send,
  User,
} from "lucide-react";
import type {
  CitationOut,
  ConversationDetailOut,
  DocumentOut,
  MessageOut,
} from "../types/api";
import { SourceInspectorPanel } from "./SourceInspectorPanel";

interface ChatWorkspaceViewProps {
  documents: DocumentOut[];
  selectedDocIds: string[];
  onToggleDocFilter: (docId: string) => void;
  onClearDocFilter: () => void;
  conversation: ConversationDetailOut | null;
  isSending: boolean;
  onSendMessage: (query: string) => Promise<void>;
}

export const ChatWorkspaceView: React.FC<ChatWorkspaceViewProps> = ({
  documents,
  selectedDocIds,
  onToggleDocFilter,
  onClearDocFilter,
  conversation,
  isSending,
  onSendMessage,
}) => {
  const [input, setInput] = useState("");
  const [activeCitation, setActiveCitation] = useState<CitationOut | null>(null);

  const readyDocs = documents.filter((d) => d.status === "ready");
  const messages: MessageOut[] = conversation?.messages ?? [];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || isSending) return;
    setInput("");
    await onSendMessage(trimmed);
  };

  return (
    <div className="grid h-[calc(100vh-4rem)] grid-cols-1 gap-5 lg:grid-cols-12">
      <div className="flex flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm lg:col-span-7">
        <div className="border-b border-slate-200 bg-slate-50/80 px-4 py-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              <Filter className="h-3.5 w-3.5" />
              Scope:
            </span>
            <button
              type="button"
              onClick={onClearDocFilter}
              className={`rounded-full px-2.5 py-1 text-[11px] font-medium transition ${
                selectedDocIds.length === 0
                  ? "bg-navy-900 text-white"
                  : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-100"
              }`}
            >
              All Documents ({readyDocs.length})
            </button>
            {readyDocs.map((doc) => {
              const active = selectedDocIds.includes(doc.id);
              return (
                <button
                  key={doc.id}
                  type="button"
                  onClick={() => onToggleDocFilter(doc.id)}
                  className={`max-w-[180px] truncate rounded-full px-2.5 py-1 text-[11px] font-medium transition ${
                    active
                      ? "bg-accent-600 text-white"
                      : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-100"
                  }`}
                >
                  {doc.original_filename}
                </button>
              );
            })}
          </div>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto p-5">
          {messages.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center text-center">
              <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-navy-900 text-white">
                <Bot className="h-6 w-6" />
              </div>
              <h2 className="text-base font-semibold text-slate-900">
                Ask DocuMind AI
              </h2>
              <p className="mt-1 max-w-md text-xs text-slate-500">
                Ask natural-language questions across your uploaded PDFs. Every answer is
                grounded in retrieved passages with clickable page-level citations.
              </p>
              {readyDocs.length > 0 && (
                <div className="mt-5 flex flex-wrap justify-center gap-2">
                  {[
                    "What is BharatGen Patram 1.5 designed for?",
                    "How does DocuMind validate uploaded PDFs?",
                    "Summarize the retrieval and citation standards.",
                  ].map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      onClick={() => setInput(prompt)}
                      className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-700 hover:border-accent-500 hover:bg-accent-50/40"
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ) : (
            messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex gap-3 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
              >
                {msg.role === "assistant" && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-navy-900 text-white">
                    <Bot className="h-4 w-4" />
                  </div>
                )}

                <div
                  className={`max-w-[85%] rounded-xl px-4 py-3 text-xs leading-relaxed ${
                    msg.role === "user"
                      ? "bg-navy-900 text-white"
                      : "border border-slate-200 bg-slate-50 text-slate-800"
                  }`}
                >
                  <div className="whitespace-pre-wrap">{msg.content}</div>

                  {msg.role === "assistant" && (
                    <div className="mt-3 border-t border-slate-200 pt-2.5">
                      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                        <span
                          className={`inline-flex items-center gap-1 font-medium ${
                            msg.grounded ? "text-emerald-700" : "text-amber-700"
                          }`}
                        >
                          {msg.grounded ? (
                            <>
                              <CheckCircle2 className="h-3.5 w-3.5" />
                              Grounded Answer
                            </>
                          ) : (
                            <>
                              <AlertTriangle className="h-3.5 w-3.5" />
                              Abstained — Insufficient Evidence
                            </>
                          )}
                        </span>
                        <span className="text-slate-400">
                          {msg.model_used} · {msg.latency_ms} ms
                        </span>
                      </div>

                      {msg.citations.length > 0 && (
                        <div className="mt-2.5 flex flex-wrap gap-1.5">
                          {msg.citations.map((cit) => {
                            const selected = activeCitation?.chunk_id === cit.chunk_id;
                            return (
                              <button
                                key={cit.chunk_id}
                                type="button"
                                onClick={() => setActiveCitation(cit)}
                                className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-1 text-[11px] font-medium transition ${
                                  selected
                                    ? "border-accent-600 bg-accent-600 text-white"
                                    : "border-slate-200 bg-white text-slate-700 hover:border-accent-500 hover:text-accent-700"
                                }`}
                              >
                                <span className="font-semibold">[{cit.citation_id}]</span>
                                <span className="max-w-[140px] truncate">{cit.document_name}</span>
                                <span className="opacity-75">p.{cit.page_number}</span>
                              </button>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  )}
                </div>

                {msg.role === "user" && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-accent-600 text-white">
                    <User className="h-4 w-4" />
                  </div>
                )}
              </div>
            ))
          )}

          {isSending && (
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <Loader2 className="h-4 w-4 animate-spin text-accent-600" />
              <span>Retrieving passages &amp; synthesizing grounded response...</span>
            </div>
          )}
        </div>

        <form onSubmit={handleSubmit} className="border-t border-slate-200 bg-white p-3">
          <div className="flex items-center gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                readyDocs.length === 0
                  ? "Upload a PDF first to start asking questions..."
                  : "Ask a question about your documents..."
              }
              disabled={readyDocs.length === 0 || isSending}
              className="flex-1 rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-900 placeholder-slate-400 focus:border-accent-500 focus:bg-white focus:outline-none disabled:opacity-60"
            />
            <button
              type="submit"
              disabled={!input.trim() || readyDocs.length === 0 || isSending}
              className="inline-flex items-center gap-1.5 rounded-lg bg-accent-600 px-4 py-2.5 text-xs font-medium text-white shadow-sm transition hover:bg-accent-700 disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" />
              Ask
            </button>
          </div>
        </form>
      </div>

      <div className="h-full overflow-hidden lg:col-span-5">
        <SourceInspectorPanel
          citation={activeCitation}
          onClose={() => setActiveCitation(null)}
        />
      </div>
    </div>
  );
};
