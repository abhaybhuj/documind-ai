import type {
  AnalyticsOut,
  ChatResponse,
  ConversationDetailOut,
  ConversationOut,
  DocumentDetailOut,
  DocumentOut,
  DocumentSummaryOut,
  HealthOut,
} from "../types/api";

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const resp = await fetch(url, options);
  if (!resp.ok) {
    let detail = `Request failed (${resp.status})`;
    try {
      const data = await resp.json();
      if (data?.detail) detail = String(data.detail);
    } catch {
      // ignore json parse error
    }
    throw new Error(detail);
  }
  if (resp.status === 204) {
    return undefined as T;
  }
  return resp.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthOut>("/api/health"),
  analytics: () => request<AnalyticsOut>("/api/analytics"),
  listDocuments: () => request<DocumentOut[]>("/api/documents"),
  getDocument: (id: string) => request<DocumentDetailOut>(`/api/documents/${id}`),
  getDocumentSummary: (id: string) => request<DocumentSummaryOut>(`/api/documents/${id}/summary`),
  deleteDocument: (id: string) => request<void>(`/api/documents/${id}`, { method: "DELETE" }),
  uploadDocuments: async (files: File[]): Promise<DocumentOut[]> => {
    const form = new FormData();
    for (const file of files) {
      form.append("files", file);
    }
    return request<DocumentOut[]>("/api/documents/upload", {
      method: "POST",
      body: form,
    });
  },
  loadSamples: () => request<DocumentOut[]>("/api/samples/load", { method: "POST" }),
  chat: (payload: {
    query: string;
    conversation_id?: string | null;
    document_ids?: string[] | null;
    top_k?: number;
  }) =>
    request<ChatResponse>("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  listConversations: () => request<ConversationOut[]>("/api/conversations"),
  getConversation: (id: string) => request<ConversationDetailOut>(`/api/conversations/${id}`),
  deleteConversation: (id: string) =>
    request<void>(`/api/conversations/${id}`, { method: "DELETE" }),
  pageImageUrl: (docId: string, pageNumber: number) =>
    `/api/documents/${docId}/pages/${pageNumber}/image`,
};
