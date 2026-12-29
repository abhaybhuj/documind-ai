import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import faiss
import numpy as np
from rank_bm25 import BM25Okapi

from app.services.embeddings import EmbeddingProvider

_WORD_RE = re.compile(r"\w+", re.UNICODE)


@dataclass
class IndexedChunk:
    chunk_id: str
    document_id: str
    document_name: str
    page_number: int
    content: str


@dataclass
class RetrievedChunk:
    chunk_id: str
    document_id: str
    document_name: str
    page_number: int
    content: str
    score: float
    semantic_score: float
    keyword_score: float


class HybridVectorStore:
    """
    FAISS (IndexFlatIP) dense vector index paired with BM25Okapi lexical retrieval.
    Supports persistent storage to disk, incremental additions, document deletion rebuilds,
    and filtered multi-document search.
    """

    def __init__(self, index_dir: Path, embedding_provider: EmbeddingProvider) -> None:
        self._index_dir = index_dir
        self._index_dir.mkdir(parents=True, exist_ok=True)
        self._faiss_path = self._index_dir / "faiss.index"
        self._meta_path = self._index_dir / "chunks_meta.json"
        self._embedder = embedding_provider

        self._chunks: List[IndexedChunk] = []
        self._index: faiss.IndexFlatIP = faiss.IndexFlatIP(self._embedder.dimension)
        self._bm25: Optional[BM25Okapi] = None
        self._load()

    @property
    def total_chunks(self) -> int:
        return len(self._chunks)

    def _load(self) -> None:
        if self._faiss_path.exists() and self._meta_path.exists():
            try:
                raw_meta = json.loads(self._meta_path.read_text(encoding="utf-8"))
                self._chunks = [IndexedChunk(**item) for item in raw_meta]
                loaded = faiss.read_index(str(self._faiss_path))
                if loaded.d == self._embedder.dimension and loaded.ntotal == len(self._chunks):
                    self._index = loaded
                else:
                    self.rebuild_from_chunks(self._chunks)
                    return
                self._rebuild_bm25()
            except Exception:
                self._chunks = []
                self._index = faiss.IndexFlatIP(self._embedder.dimension)
                self._bm25 = None

    def _save(self) -> None:
        faiss.write_index(self._index, str(self._faiss_path))
        meta = [
            {
                "chunk_id": c.chunk_id,
                "document_id": c.document_id,
                "document_name": c.document_name,
                "page_number": c.page_number,
                "content": c.content,
            }
            for c in self._chunks
        ]
        self._meta_path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")

    def _rebuild_bm25(self) -> None:
        if not self._chunks:
            self._bm25 = None
            return
        tokenized = [_WORD_RE.findall(c.content.lower()) or [""] for c in self._chunks]
        self._bm25 = BM25Okapi(tokenized)

    def add_chunks(self, new_chunks: List[IndexedChunk]) -> None:
        if not new_chunks:
            return
        vectors = self._embedder.embed_texts([c.content for c in new_chunks])
        self._index.add(vectors)
        self._chunks.extend(new_chunks)
        self._rebuild_bm25()
        self._save()

    def remove_document(self, document_id: str) -> None:
        remaining = [c for c in self._chunks if c.document_id != document_id]
        if len(remaining) == len(self._chunks):
            return
        self.rebuild_from_chunks(remaining)

    def rebuild_from_chunks(self, chunks: List[IndexedChunk]) -> None:
        self._chunks = list(chunks)
        self._index = faiss.IndexFlatIP(self._embedder.dimension)
        if self._chunks:
            vectors = self._embedder.embed_texts([c.content for c in self._chunks])
            self._index.add(vectors)
        self._rebuild_bm25()
        self._save()

    def search(
        self,
        query: str,
        top_k: int = 6,
        document_ids: Optional[List[str]] = None,
        hybrid_alpha: float = 0.65,
    ) -> List[RetrievedChunk]:
        if not self._chunks or not query.strip():
            return []

        allowed_ids = set(document_ids) if document_ids else None
        n_total = len(self._chunks)

        q_vec = self._embedder.embed_query(query).reshape(1, -1)
        search_k = n_total if allowed_ids else min(n_total, max(top_k * 4, 24))
        dense_scores_arr, dense_indices_arr = self._index.search(q_vec, search_k)

        dense_map: Dict[int, float] = {}
        for score, idx in zip(dense_scores_arr[0], dense_indices_arr[0]):
            if idx >= 0:
                dense_map[int(idx)] = max(0.0, float(score))

        bm25_map: Dict[int, float] = {}
        if self._bm25 is not None:
            q_tokens = _WORD_RE.findall(query.lower())
            if q_tokens:
                raw_bm25 = self._bm25.get_scores(q_tokens)
                max_bm25 = float(np.max(raw_bm25)) if len(raw_bm25) > 0 else 0.0
                if max_bm25 > 0.0:
                    for idx, val in enumerate(raw_bm25):
                        if val > 0:
                            bm25_map[idx] = float(val) / max_bm25

        candidate_indices = set(dense_map.keys()) | set(bm25_map.keys())
        scored: List[RetrievedChunk] = []

        for idx in candidate_indices:
            chunk = self._chunks[idx]
            if allowed_ids is not None and chunk.document_id not in allowed_ids:
                continue
            sem = dense_map.get(idx, 0.0)
            kw = bm25_map.get(idx, 0.0)
            combined = hybrid_alpha * sem + (1.0 - hybrid_alpha) * kw
            scored.append(
                RetrievedChunk(
                    chunk_id=chunk.chunk_id,
                    document_id=chunk.document_id,
                    document_name=chunk.document_name,
                    page_number=chunk.page_number,
                    content=chunk.content,
                    score=round(combined, 4),
                    semantic_score=round(sem, 4),
                    keyword_score=round(kw, 4),
                )
            )

        scored.sort(key=lambda r: r.score, reverse=True)
        return scored[:top_k]
