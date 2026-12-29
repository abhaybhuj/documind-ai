from typing import List, Optional
from pydantic import BaseModel, Field


class HealthOut(BaseModel):
    status: str
    app_name: str
    patram_mode: str
    patram_model_id: str
    embedding_provider: str
    documents_count: int
    chunks_count: int


class DocumentOut(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_size_bytes: int
    page_count: int
    word_count: int
    chunk_count: int
    title: str
    author: str
    status: str
    error_message: Optional[str] = None
    summary: Optional[str] = None
    created_at: str


class PageTextOut(BaseModel):
    page_number: int
    word_count: int
    text: str


class DocumentDetailOut(DocumentOut):
    pages: List[PageTextOut] = Field(default_factory=list)


class DocumentSummaryOut(BaseModel):
    document_id: str
    filename: str
    summary: str
    key_points: List[str] = Field(default_factory=list)
    page_count: int
    word_count: int
    model_used: str


class CitationOut(BaseModel):
    citation_id: int
    chunk_id: str
    document_id: str
    document_name: str
    page_number: int
    excerpt: str
    score: float
    semantic_score: float
    keyword_score: float


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    conversation_id: Optional[str] = None
    document_ids: Optional[List[str]] = None
    top_k: int = Field(default=6, ge=1, le=15)


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    answer: str
    grounded: bool
    abstained: bool
    model_used: str
    patram_mode: str
    latency_ms: int
    citations: List[CitationOut] = Field(default_factory=list)


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    grounded: bool
    model_used: str
    citations: List[CitationOut] = Field(default_factory=list)
    latency_ms: int
    created_at: str


class ConversationOut(BaseModel):
    id: str
    title: str
    message_count: int
    created_at: str
    updated_at: str


class ConversationDetailOut(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    messages: List[MessageOut] = Field(default_factory=list)


class AnalyticsOut(BaseModel):
    total_documents: int
    ready_documents: int
    total_pages: int
    total_words: int
    total_chunks: int
    total_conversations: int
    total_queries: int
    grounded_queries: int
    abstained_queries: int
    avg_latency_ms: float
    patram_mode: str
    embedding_provider: str
