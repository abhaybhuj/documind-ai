export interface HealthOut {
  status: string;
  app_name: string;
  patram_mode: string;
  patram_model_id: string;
  embedding_provider: string;
  documents_count: number;
  chunks_count: number;
}

export interface DocumentOut {
  id: string;
  filename: string;
  original_filename: string;
  file_size_bytes: number;
  page_count: number;
  word_count: number;
  chunk_count: number;
  title: string;
  author: string;
  status: "processing" | "ready" | "failed" | string;
  error_message?: string | null;
  summary?: string | null;
  created_at: string;
}

export interface PageTextOut {
  page_number: number;
  word_count: number;
  text: string;
}

export interface DocumentDetailOut extends DocumentOut {
  pages: PageTextOut[];
}

export interface DocumentSummaryOut {
  document_id: string;
  filename: string;
  summary: string;
  key_points: string[];
  page_count: number;
  word_count: number;
  model_used: string;
}

export interface CitationOut {
  citation_id: number;
  chunk_id: string;
  document_id: string;
  document_name: string;
  page_number: number;
  excerpt: string;
  score: number;
  semantic_score: number;
  keyword_score: number;
}

export interface ChatResponse {
  conversation_id: string;
  message_id: string;
  answer: string;
  grounded: boolean;
  abstained: boolean;
  model_used: string;
  patram_mode: string;
  latency_ms: number;
  citations: CitationOut[];
}

export interface MessageOut {
  id: string;
  role: "user" | "assistant";
  content: string;
  grounded: boolean;
  model_used: string;
  citations: CitationOut[];
  latency_ms: number;
  created_at: string;
}

export interface ConversationOut {
  id: string;
  title: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetailOut {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages: MessageOut[];
}

export interface AnalyticsOut {
  total_documents: number;
  ready_documents: number;
  total_pages: number;
  total_words: number;
  total_chunks: number;
  total_conversations: number;
  total_queries: number;
  grounded_queries: number;
  abstained_queries: number;
  avg_latency_ms: number;
  patram_mode: string;
  embedding_provider: string;
}
