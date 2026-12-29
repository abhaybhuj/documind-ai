# DocuMind AI — Hackathon Presentation Outline

**Track:** BharatGen Hackathon Track 2 — *Read, Then Retrieve*

---

## 1. The Problem
- Enterprises, researchers, and public-sector teams deal with dense, multi-page PDFs (policies, technical specs, multilingual forms, reports).
- Standard LLM chatbots hallucinate facts, lose page provenance, and fail silently when evidence is missing.
- Users need **verifiable, page-level truth**—not plausible-sounding guesses.

## 2. Our Innovation: "Read, Then Retrieve"
- **Page-Preserving Ingestion**: Every PDF page is extracted with exact page numbers, word counts, and rendered PNGs for visual inspection.
- **Hybrid Retrieval (FAISS + BM25)**: Combines dense semantic similarity with BM25 lexical precision so exact identifiers, numbers, and multilingual terms are never missed.
- **BharatGen Patram 1.5 Adapter**: Built specifically around `bharatgenai/Patram1.5-7B` (multimodal document understanding + OCR 3.0 + native abstention), with a clean `PatramProvider` supporting Hugging Face Inference API, self-hosted vLLM, and a deterministic Grounded Demo mode.
- **Strict Abstention Gate**: Refuses to guess when evidence is insufficient and never fabricates citations.

## 3. Architecture
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS — executive SaaS workspace with Dashboard, Document Library, AI Chat Workspace, Clickable Source Citations + PDF Page Image Inspector, and RAG Analytics.
- **Backend**: Python 3.12, FastAPI, Pydantic, PyMuPDF, FAISS (`IndexFlatIP`), `rank_bm25`, SQLite.
- **Isolation & Security**: File signature validation (`%PDF-`), encrypted PDF rejection, size/page limits, UUID-prefixed sanitized storage, and environment-based secrets.

## 4. Evaluation & Verification
- **Automated Test Suite**:
  - Backend `pytest`: PDF validation, PyMuPDF extraction, PNG rendering, sentence-aware chunking, hybrid retrieval, page-level citation accuracy, abstention on out-of-scope queries, and conversation persistence.
  - Frontend `vitest` + `tsc`: Component rendering, navigation, and strict TypeScript build verification.
- **Live Analytics**: Real-time tracking of grounding rate, safe abstentions, average query latency, and corpus coverage.

## 5. Impact
- Enables **auditable AI** for legal, healthcare, governance, and engineering teams across India's multilingual document ecosystem.
- Ready for immediate local deployment or GPU-backed Patram 1.5 scaling via vLLM with zero code changes.
