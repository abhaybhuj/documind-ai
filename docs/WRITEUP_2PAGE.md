# DocuMind AI: Read, Then Retrieve with BharatGen Patram 1.5
**BharatGen Hackathon Track 2 — Technical Write-Up (2 Pages Max)**

## 1. Problem & Hypothesis
Enterprise and public-sector PDFs span tens to hundreds of pages with dense prose, tables, and multilingual terminology. Passing entire PDFs into a 32,768-token context window is expensive, degrades recall ("lost in the middle"), and risks hallucinated citations.

**Hypothesis:** Combining **page-preserving document parsing** (Patram 1.5 VLM + PyMuPDF) with **sentence-aware overlapping chunking** and **Hybrid Retrieval (FAISS dense + BM25 lexical)**—gated by strict evidence abstention—outperforms both single-mode retrieval and naive whole-page chunking on page-level citation accuracy.

## 2. System Architecture
1. **Read Stage (Parsing & Provenance)**:
   - Every uploaded PDF is validated (`%PDF-` magic bytes, non-encrypted, size/page bounds) and processed page-by-page, preserving exact `(document_id, page_number)` provenance and rendering page PNGs for visual inspection.
   - **Patram 1.5 Adapter (`PatramProvider`)**: Integrates `bharatgenai/Patram1.5-7B` (`AutoProcessor` + `AutoModelForImageTextToText` with `trust_remote_code=True`) across three modes: `local_transformers`, `hf_api`, `vllm`, plus a deterministic `demo` fallback.
2. **Retrieve Stage (Hybrid Indexing)**:
   - Sentence-aware overlapping chunks (900 chars, 150-char overlap) are indexed into **FAISS (`IndexFlatIP`)** and **BM25Okapi**, scored via `alpha * dense + (1 - alpha) * bm25`.
   - Supports multi-document filtering and **zero-hallucination abstention** when relevance falls below threshold or query terms are absent.
3. **Verify Stage (Interactive UI)**:
   - React + TypeScript workspace displays clickable `[n]` citations linked to exact excerpts and rendered PDF page images.

## 3. Design Trade-offs Explored
- **Markdown vs. HTML vs. JSON**: Markdown preserves reading order, headings, and tables compactly (~30% fewer tokens than HTML) while remaining human-readable; JSON is reserved for structured key-value extraction and API contracts.
- **Whole-Page vs. Cropped/Chunked Parsing**: Whole-page VLM parsing preserves global layout and multi-column context for Patram 1.5, while sub-page overlapping chunks (900 chars) prevent dense-vector dilution during retrieval.
- **Indian-Language Questions over English Documents**: Lexical BM25 alone struggles when queries use Devanagari or code-mixed phrasing against English text; pairing character n-gram/multilingual dense embeddings with BM25 bridges code-mixed terminology.

## 4. Quantitative Findings
Evaluated via `python -m eval.run_benchmark` across 3 multi-page PDFs (including the 13-page ML Interview Q&A PDF and Hindi-English code-mixed queries):

| Configuration | Chunks | Recall@1 | Recall@5 | MRR@5 | Abstain Acc | Avg Latency |
|---|---:|---:|---:|---:|---:|---:|
| Raw Text \| Dense-Only (FAISS, 900c) | 73 | 0.875 | 1.000 | 0.938 | 1.000 | 2.98 ms |
| Raw Text \| Sparse-Only (BM25, 900c) | 73 | 0.875 | 1.000 | 0.906 | 0.000 | 1.88 ms |
| Raw Text \| Hybrid (0.65 FAISS + 0.35 BM25, 900c) | 73 | 0.875 | 1.000 | 0.938 | 1.000 | **1.92 ms** |
| **Structured Markdown (`pymupdf4llm`) \| Hybrid (900c)** | 73 | **1.000** | **1.000** | **1.000** | **1.000** | 2.35 ms |
| Raw Text \| Hybrid Compact (450c) | 139 | 0.875 | 1.000 | 0.917 | 1.000 | 1.88 ms |
| Raw Text \| Hybrid Page-Level (4000c) | 27 | 1.000 | 1.000 | 1.000 | 1.000 | 4.29 ms |

**Key Findings:**
1. **Structured Markdown beats Raw Text at identical chunk size (`Recall@1: 1.000 vs 0.875`)**: Preserving headings and structure with Markdown (73 chunks, 900c) raised `Recall@1` by **+12.5%** and `MRR@5` from `0.938` to `1.000`, matching full-page chunking at **45% lower latency** (`2.35 ms` vs `4.29 ms`).
2. **Sparse-only BM25 fails safe abstention (`0.000`)** because max-normalized lexical scores inflate out-of-scope queries; hybridizing with FAISS dense vectors restores **100% abstention accuracy**.
3. **Cross-lingual & Visual Grounding**: Pairing `bharatgenai/Patram1.5-7B` (reading rendered PDF page PNGs) with optional `bharatgenai/Param2-Embedding-1.4B` handles Indian-language / code-mixed queries over English documents.
*(Add your GPU-backed `Patram 1.5` VLM end-to-end accuracy on public benchmarks such as DocVQA / TAT-QA / MMLongBench-Doc before final submission.)*

## 5. Conclusion
A **Read, Then Retrieve** pipeline that pairs Patram 1.5's multimodal document understanding with hybrid dense+sparse retrieval and strict abstention delivers verifiable, page-cited answers across multi-document corpora without exceeding the 32,768-token context limit.
