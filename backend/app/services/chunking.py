import re
import uuid
from dataclasses import dataclass
from typing import List

from app.services.pdf_service import ExtractedPage


@dataclass
class TextChunk:
    id: str
    document_id: str
    page_number: int
    chunk_index: int
    char_start: int
    char_end: int
    content: str
    token_estimate: int


_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?।])\s+|\n{2,}")


def chunk_document_pages(
    document_id: str,
    pages: List[ExtractedPage],
    chunk_size_chars: int = 900,
    chunk_overlap_chars: int = 150,
) -> List[TextChunk]:
    """Split extracted pages into overlapping, sentence-aware chunks preserving page metadata."""
    chunks: List[TextChunk] = []
    global_idx = 0

    for page in pages:
        text = page.text.strip()
        if not text:
            continue

        page_chunks = _split_page_text(text, chunk_size_chars, chunk_overlap_chars)
        for char_start, char_end, chunk_text in page_chunks:
            chunks.append(
                TextChunk(
                    id=uuid.uuid4().hex,
                    document_id=document_id,
                    page_number=page.page_number,
                    chunk_index=global_idx,
                    char_start=char_start,
                    char_end=char_end,
                    content=chunk_text,
                    token_estimate=max(1, len(chunk_text.split())),
                )
            )
            global_idx += 1

    return chunks


def _split_page_text(text: str, chunk_size: int, overlap: int) -> List[tuple[int, int, str]]:
    if len(text) <= chunk_size:
        return [(0, len(text), text)]

    segments = [s.strip() for s in _SENTENCE_SPLIT_RE.split(text) if s.strip()]
    if not segments:
        segments = [text]

    results: List[tuple[int, int, str]] = []
    current_parts: List[str] = []
    current_len = 0
    cursor = 0

    for seg in segments:
        if len(seg) > chunk_size:
            if current_parts:
                joined = " ".join(current_parts)
                start = text.find(current_parts[0], max(0, cursor - len(joined) - 50))
                if start == -1:
                    start = cursor
                end = min(len(text), start + len(joined))
                results.append((start, end, joined))
                cursor = end
                current_parts = []
                current_len = 0

            step = max(100, chunk_size - overlap)
            for pos in range(0, len(seg), step):
                sub = seg[pos : pos + chunk_size].strip()
                if sub:
                    abs_start = text.find(sub, cursor)
                    if abs_start == -1:
                        abs_start = cursor
                    abs_end = min(len(text), abs_start + len(sub))
                    results.append((abs_start, abs_end, sub))
                    cursor = abs_end
            continue

        added_len = len(seg) + (1 if current_parts else 0)
        if current_len + added_len > chunk_size and current_parts:
            joined = " ".join(current_parts)
            start = text.find(current_parts[0], max(0, cursor - len(joined) - 50))
            if start == -1:
                start = cursor
            end = min(len(text), start + len(joined))
            results.append((start, end, joined))
            cursor = end

            overlap_parts: List[str] = []
            overlap_len = 0
            for prev in reversed(current_parts):
                if overlap_len + len(prev) + 1 <= overlap:
                    overlap_parts.insert(0, prev)
                    overlap_len += len(prev) + 1
                else:
                    break
            current_parts = overlap_parts
            current_len = overlap_len

        current_parts.append(seg)
        current_len += len(seg) + (1 if len(current_parts) > 1 else 0)

    if current_parts:
        joined = " ".join(current_parts)
        start = text.find(current_parts[0], max(0, cursor - len(joined) - 50))
        if start == -1:
            start = max(0, len(text) - len(joined))
        end = min(len(text), start + len(joined))
        results.append((start, end, joined))

    return results
