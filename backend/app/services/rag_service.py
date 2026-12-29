import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from app.core.config import Settings
from app.core.database import get_db
from app.models.schemas import (
    AnalyticsOut,
    ChatRequest,
    ChatResponse,
    CitationOut,
    ConversationDetailOut,
    ConversationOut,
    DocumentDetailOut,
    DocumentOut,
    MessageOut,
    PageTextOut,
)
from app.services.chunking import chunk_document_pages
from app.services.patram_adapter import PatramProvider
from app.services.pdf_service import (
    PDFValidationError,
    extract_pdf_pages,
    save_upload_file,
    validate_pdf_bytes,
)
from app.services.summary_service import generate_document_summary
from app.services.vector_store import HybridVectorStore, IndexedChunk


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class RAGService:
    """Coordinates document ingestion, hybrid retrieval, grounded generation, and persistence."""

    def __init__(
        self,
        settings: Settings,
        vector_store: HybridVectorStore,
        patram: PatramProvider,
    ) -> None:
        self._settings = settings
        self._vector_store = vector_store
        self._patram = patram

    def ingest_pdf(self, content: bytes, original_filename: str) -> DocumentOut:
        validate_pdf_bytes(content, original_filename, self._settings.MAX_FILE_SIZE_MB)
        doc_id, safe_name, stored_path = save_upload_file(
            content, original_filename, self._settings.UPLOAD_DIR
        )
        now = _utc_now()

        with get_db(self._settings.SQLITE_DB_PATH) as conn:
            conn.execute(
                """
                INSERT INTO documents (
                    id, filename, original_filename, file_path, file_size_bytes,
                    status, created_at
                ) VALUES (?, ?, ?, ?, ?, 'processing', ?)
                """,
                (doc_id, safe_name, original_filename, str(stored_path), len(content), now),
            )

        try:
            extracted = extract_pdf_pages(stored_path, max_pages=self._settings.MAX_PAGES_PER_PDF)
            chunks = chunk_document_pages(
                document_id=doc_id,
                pages=extracted.pages,
                chunk_size_chars=self._settings.CHUNK_SIZE_CHARS,
                chunk_overlap_chars=self._settings.CHUNK_OVERLAP_CHARS,
            )

            summary_text, _ = generate_document_summary(
                filename=safe_name,
                pages=[(p.page_number, p.text) for p in extracted.pages],
            )

            with get_db(self._settings.SQLITE_DB_PATH) as conn:
                for page in extracted.pages:
                    conn.execute(
                        """
                        INSERT INTO pages (id, document_id, page_number, text, word_count)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (uuid.uuid4().hex, doc_id, page.page_number, page.text, page.word_count),
                    )
                for chunk in chunks:
                    conn.execute(
                        """
                        INSERT INTO chunks (
                            id, document_id, page_number, chunk_index,
                            char_start, char_end, content, token_estimate
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            chunk.id,
                            chunk.document_id,
                            chunk.page_number,
                            chunk.chunk_index,
                            chunk.char_start,
                            chunk.char_end,
                            chunk.content,
                            chunk.token_estimate,
                        ),
                    )
                conn.execute(
                    """
                    UPDATE documents
                    SET page_count = ?, word_count = ?, chunk_count = ?,
                        title = ?, author = ?, summary = ?, status = 'ready'
                    WHERE id = ?
                    """,
                    (
                        extracted.page_count,
                        extracted.word_count,
                        len(chunks),
                        extracted.title or safe_name,
                        extracted.author,
                        summary_text,
                        doc_id,
                    ),
                )

            indexed_chunks = [
                IndexedChunk(
                    chunk_id=c.id,
                    document_id=doc_id,
                    document_name=safe_name,
                    page_number=c.page_number,
                    content=c.content,
                )
                for c in chunks
            ]
            self._vector_store.add_chunks(indexed_chunks)

        except PDFValidationError as exc:
            with get_db(self._settings.SQLITE_DB_PATH) as conn:
                conn.execute(
                    "UPDATE documents SET status = 'failed', error_message = ? WHERE id = ?",
                    (str(exc), doc_id),
                )
            if stored_path.exists():
                stored_path.unlink(missing_ok=True)
            raise
        except Exception as exc:
            with get_db(self._settings.SQLITE_DB_PATH) as conn:
                conn.execute(
                    "UPDATE documents SET status = 'failed', error_message = ? WHERE id = ?",
                    (str(exc), doc_id),
                )
            raise

        doc_out = self.get_document(doc_id)
        assert doc_out is not None
        return doc_out

    def list_documents(self) -> List[DocumentOut]:
        with get_db(self._settings.SQLITE_DB_PATH) as conn:
            rows = conn.execute(
                "SELECT * FROM documents ORDER BY created_at DESC"
            ).fetchall()
        return [self._row_to_document(r) for r in rows]

    def get_document(self, document_id: str) -> Optional[DocumentOut]:
        with get_db(self._settings.SQLITE_DB_PATH) as conn:
            row = conn.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
        return self._row_to_document(row) if row else None

    def get_document_detail(self, document_id: str) -> Optional[DocumentDetailOut]:
        with get_db(self._settings.SQLITE_DB_PATH) as conn:
            doc_row = conn.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
            if not doc_row:
                return None
            page_rows = conn.execute(
                "SELECT page_number, word_count, text FROM pages WHERE document_id = ? ORDER BY page_number ASC",
                (document_id,),
            ).fetchall()

        doc = self._row_to_document(doc_row)
        return DocumentDetailOut(
            **doc.model_dump(),
            pages=[
                PageTextOut(
                    page_number=p["page_number"],
                    word_count=p["word_count"],
                    text=p["text"],
                )
                for p in page_rows
            ],
        )

    def get_document_file_path(self, document_id: str) -> Optional[Path]:
        with get_db(self._settings.SQLITE_DB_PATH) as conn:
            row = conn.execute("SELECT file_path FROM documents WHERE id = ?", (document_id,)).fetchone()
        if not row:
            return None
        return Path(row["file_path"])

    def delete_document(self, document_id: str) -> bool:
        with get_db(self._settings.SQLITE_DB_PATH) as conn:
            row = conn.execute("SELECT file_path FROM documents WHERE id = ?", (document_id,)).fetchone()
            if not row:
                return False
            file_path = Path(row["file_path"])
            conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))

        self._vector_store.remove_document(document_id)
        if file_path.exists():
            file_path.unlink(missing_ok=True)
        return True

    def answer_question(self, req: ChatRequest) -> ChatResponse:
        t0 = time.perf_counter()
        query = req.query.strip()

        conv_id = req.conversation_id
        now = _utc_now()
        with get_db(self._settings.SQLITE_DB_PATH) as conn:
            if conv_id:
                existing = conn.execute(
                    "SELECT id FROM conversations WHERE id = ?", (conv_id,)
                ).fetchone()
                if not existing:
                    conv_id = None

            if not conv_id:
                conv_id = uuid.uuid4().hex
                title = query[:64] + ("..." if len(query) > 64 else "")
                conn.execute(
                    "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                    (conv_id, title, now, now),
                )

            user_msg_id = uuid.uuid4().hex
            conn.execute(
                """
                INSERT INTO messages (
                    id, conversation_id, role, content, grounded, model_used, citations_json, latency_ms, created_at
                ) VALUES (?, ?, 'user', ?, 1, '', '[]', 0, ?)
                """,
                (user_msg_id, conv_id, query, now),
            )

        retrieved = self._vector_store.search(
            query=query,
            top_k=req.top_k,
            document_ids=req.document_ids,
            hybrid_alpha=self._settings.HYBRID_ALPHA,
        )

        evidence = [c for c in retrieved if c.score >= self._settings.MIN_RELEVANCE_SCORE]

        doc_paths: Dict[str, Path] = {}
        if evidence:
            doc_ids = list({c.document_id for c in evidence})
            placeholders = ",".join("?" for _ in doc_ids)
            with get_db(self._settings.SQLITE_DB_PATH) as conn:
                rows = conn.execute(
                    f"SELECT id, file_path FROM documents WHERE id IN ({placeholders})",
                    doc_ids,
                ).fetchall()
                doc_paths = {r["id"]: Path(r["file_path"]) for r in rows}

        gen = self._patram.generate_grounded_answer(query=query, evidence=evidence, document_paths=doc_paths)

        citations: List[CitationOut] = []
        if not gen.abstained:
            for idx, chunk in enumerate(evidence, start=1):
                excerpt = chunk.content[:360].strip()
                if len(chunk.content) > 360:
                    excerpt += "..."
                citations.append(
                    CitationOut(
                        citation_id=idx,
                        chunk_id=chunk.chunk_id,
                        document_id=chunk.document_id,
                        document_name=chunk.document_name,
                        page_number=chunk.page_number,
                        excerpt=excerpt,
                        score=chunk.score,
                        semantic_score=chunk.semantic_score,
                        keyword_score=chunk.keyword_score,
                    )
                )

        latency_ms = int((time.perf_counter() - t0) * 1000)
        assistant_msg_id = uuid.uuid4().hex
        done_now = _utc_now()

        with get_db(self._settings.SQLITE_DB_PATH) as conn:
            conn.execute(
                """
                INSERT INTO messages (
                    id, conversation_id, role, content, grounded, model_used, citations_json, latency_ms, created_at
                ) VALUES (?, ?, 'assistant', ?, ?, ?, ?, ?, ?)
                """,
                (
                    assistant_msg_id,
                    conv_id,
                    gen.answer,
                    0 if gen.abstained else 1,
                    gen.model_used,
                    json.dumps([c.model_dump() for c in citations], ensure_ascii=False),
                    latency_ms,
                    done_now,
                ),
            )
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (done_now, conv_id),
            )

        return ChatResponse(
            conversation_id=conv_id,
            message_id=assistant_msg_id,
            answer=gen.answer,
            grounded=not gen.abstained,
            abstained=gen.abstained,
            model_used=gen.model_used,
            patram_mode=gen.patram_mode,
            latency_ms=latency_ms,
            citations=citations,
        )

    def list_conversations(self) -> List[ConversationOut]:
        with get_db(self._settings.SQLITE_DB_PATH) as conn:
            rows = conn.execute(
                """
                SELECT c.id, c.title, c.created_at, c.updated_at, COUNT(m.id) AS message_count
                FROM conversations c
                LEFT JOIN messages m ON m.conversation_id = c.id
                GROUP BY c.id
                ORDER BY c.updated_at DESC
                """
            ).fetchall()
        return [
            ConversationOut(
                id=r["id"],
                title=r["title"],
                message_count=r["message_count"],
                created_at=r["created_at"],
                updated_at=r["updated_at"],
            )
            for r in rows
        ]

    def get_conversation(self, conversation_id: str) -> Optional[ConversationDetailOut]:
        with get_db(self._settings.SQLITE_DB_PATH) as conn:
            conv = conn.execute(
                "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
            ).fetchone()
            if not conv:
                return None
            msgs = conn.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
                (conversation_id,),
            ).fetchall()

        return ConversationDetailOut(
            id=conv["id"],
            title=conv["title"],
            created_at=conv["created_at"],
            updated_at=conv["updated_at"],
            messages=[
                MessageOut(
                    id=m["id"],
                    role=m["role"],
                    content=m["content"],
                    grounded=bool(m["grounded"]),
                    model_used=m["model_used"] or "",
                    citations=[CitationOut(**c) for c in json.loads(m["citations_json"] or "[]")],
                    latency_ms=m["latency_ms"] or 0,
                    created_at=m["created_at"],
                )
                for m in msgs
            ],
        )

    def delete_conversation(self, conversation_id: str) -> bool:
        with get_db(self._settings.SQLITE_DB_PATH) as conn:
            cur = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
            return cur.rowcount > 0

    def get_analytics(self) -> AnalyticsOut:
        with get_db(self._settings.SQLITE_DB_PATH) as conn:
            doc_stats = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_docs,
                    SUM(CASE WHEN status = 'ready' THEN 1 ELSE 0 END) AS ready_docs,
                    COALESCE(SUM(page_count), 0) AS total_pages,
                    COALESCE(SUM(word_count), 0) AS total_words,
                    COALESCE(SUM(chunk_count), 0) AS total_chunks
                FROM documents
                """
            ).fetchone()
            conv_count = conn.execute("SELECT COUNT(*) AS cnt FROM conversations").fetchone()["cnt"]
            msg_stats = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_queries,
                    COALESCE(SUM(CASE WHEN grounded = 1 THEN 1 ELSE 0 END), 0) AS grounded_queries,
                    COALESCE(SUM(CASE WHEN grounded = 0 THEN 1 ELSE 0 END), 0) AS abstained_queries,
                    COALESCE(AVG(latency_ms), 0) AS avg_latency_ms
                FROM messages
                WHERE role = 'assistant'
                """
            ).fetchone()

        return AnalyticsOut(
            total_documents=doc_stats["total_docs"] or 0,
            ready_documents=doc_stats["ready_docs"] or 0,
            total_pages=doc_stats["total_pages"] or 0,
            total_words=doc_stats["total_words"] or 0,
            total_chunks=doc_stats["total_chunks"] or 0,
            total_conversations=conv_count or 0,
            total_queries=msg_stats["total_queries"] or 0,
            grounded_queries=msg_stats["grounded_queries"] or 0,
            abstained_queries=msg_stats["abstained_queries"] or 0,
            avg_latency_ms=round(float(msg_stats["avg_latency_ms"] or 0.0), 1),
            patram_mode=self._settings.PATRAM_MODE,
            embedding_provider=self._settings.EMBEDDING_PROVIDER,
        )

    @staticmethod
    def _row_to_document(row) -> DocumentOut:
        return DocumentOut(
            id=row["id"],
            filename=row["filename"],
            original_filename=row["original_filename"],
            file_size_bytes=row["file_size_bytes"],
            page_count=row["page_count"],
            word_count=row["word_count"],
            chunk_count=row["chunk_count"],
            title=row["title"] or row["filename"],
            author=row["author"] or "",
            status=row["status"],
            error_message=row["error_message"],
            summary=row["summary"],
            created_at=row["created_at"],
        )
