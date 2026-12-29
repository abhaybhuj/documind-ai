

https://github.com/user-attachments/assets/5f2780b3-9ffe-4545-8f76-7890c36fb9f1

# DocuMind AI — Read, Then Retrieve

**BharatGen Hackathon Track 2: Read, Then Retrieve**

DocuMind AI is an evidence-grounded document understanding and retrieval platform. Users can upload one or multiple PDFs, inspect page-level extractions and summaries, ask natural-language questions, and verify every answer against clickable page-level citations and rendered PDF page previews.

---

## Key Features

- **Secure PDF Ingestion & Extraction**: Validates `.pdf` extension, `%PDF-` magic bytes, file size limits, and page limits; rejects encrypted PDFs; extracts text page-by-page with PyMuPDF (`pymupdf`) and renders page PNGs for visual source inspection.
- **Hybrid RAG Pipeline**: Sentence-aware overlapping chunking with page/character metadata, replaceable `EmbeddingProvider` interface (`local_hash_ngram` zero-download default or `openai_compatible`), **FAISS** (`IndexFlatIP`) dense search + **BM25** (`rank_bm25`) lexical scoring.
- **BharatGen Patram 1.5 Integration (`bharatgenai/Patram1.5-7B`)**:
  - Isolated behind `PatramProvider` in `backend/app/services/patram_adapter.py`.
  - **`demo` mode** (default): Deterministic evidence-grounded extractive synthesis with inline `[n]` citations and strict abstention when evidence is missing.
  - **`hf_api` mode**: Calls Hugging Face Serverless Inference API (`https://api-inference.huggingface.co/models/bharatgenai/Patram1.5-7B`) with rendered page image + grounded prompt (requires `HF_API_TOKEN` and model-card access approval on Hugging Face).
  - **`vllm` mode**: Calls a self-hosted OpenAI-compatible vLLM endpoint (`/v1/chat/completions`) serving `bharatgenai/Patram1.5-7B` with multimodal page image + grounded prompt.
- **Strict Grounding & Zero-Hallucination Abstention**: If retrieved evidence is below the relevance threshold or lacks supporting terms, DocuMind AI explicitly responds: *"The answer was not found in the provided documents."* with zero fabricated citations.
- **Executive SaaS UI**: React + TypeScript + Vite + Tailwind CSS featuring Dashboard KPIs, Drag-and-Drop Upload + 1-click Sample PDFs, Document Library with automated summaries, Multi-Document AI Workspace, Clickable Source Citations Panel with rendered PDF page previews, Conversation History, and RAG Analytics.

---

## Architecture

```mermaid
flowchart LR
    UI["React + TypeScript UI (Vite / Tailwind)"] -->|/api/*| API["FastAPI Backend"]
    API --> PDF["PyMuPDF Extractor & Page Renderer"]
    PDF --> Chunk["Sentence-Aware Chunker"]
    Chunk --> Emb["EmbeddingProvider (Local / OpenAI-Compatible)"]
    Emb --> FAISS["FAISS IndexFlatIP + BM25 Hybrid Store"]
    API --> DB["SQLite (documents, pages, chunks, conversations, messages)"]
    FAISS --> RAG["RAG Orchestrator & Grounding Gate"]
    RAG --> Patram["PatramProvider (demo | hf_api | vllm)"]
    Patram -->|"Answer + Verified Page Citations"| UI
```

---

## Project Structure

```text
documind-ai/
├── .env.example
├── README.md
├── docs/
│   └── HACKATHON_PRESENTATION.md
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py
│   │   ├── api/routes.py
│   │   ├── core/config.py
│   │   ├── core/database.py
│   │   ├── models/schemas.py
│   │   └── services/
│   │       ├── pdf_service.py
│   │       ├── chunking.py
│   │       ├── embeddings.py
│   │       ├── vector_store.py
│   │       ├── patram_adapter.py
│   │       ├── rag_service.py
│   │       └── summary_service.py
│   └── tests/
│       ├── test_pdf_and_chunking.py
│       └── test_rag_and_citations.py
└── frontend/
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── App.tsx
        ├── api/client.ts
        ├── types/api.ts
        └── components/
            ├── Sidebar.tsx
            ├── DashboardView.tsx
            ├── UploadDropzone.tsx
            ├── DocumentLibraryView.tsx
            ├── ChatWorkspaceView.tsx
            ├── SourceInspectorPanel.tsx
            └── AnalyticsView.tsx
```

---

## Installation & Startup

### 1. Configure Environment & `HF_TOKEN`

```powershell
cd d:\documind-ai
Copy-Item .env.example .env
```

By default, `PATRAM_MODE=demo` and `EMBEDDING_PROVIDER=local_hash_ngram` work out of the box with zero external API keys.

#### How to get and use `HF_TOKEN` for Patram 1.5 (`bharatgenai/Patram1.5-7B`)
1. Sign in at https://huggingface.co and open https://huggingface.co/bharatgenai/Patram1.5-7B.
2. Click **Agree and access repository** to accept the gated model conditions.
3. Create a **Read** token at https://huggingface.co/settings/tokens (starts with `hf_...`).
4. Paste it into your local `.env` (never commit `.env` to Git):
   ```env
   HF_TOKEN=hf_your_token_here
   ```

#### Choose how to run Patram 1.5:
- **Cloud GPU (Colab or Kaggle — recommended if your PC has < 16 GB VRAM)**:
  Upload `docs/Patram_1_5_Kaggle_Server.ipynb` (or `docs/Patram_1_5_Colab_Server.ipynb`), enter your `HF_TOKEN` in Secrets or at the prompt, and set `PATRAM_MODE=vllm` + your tunnel URL as `PATRAM_VLLM_BASE_URL` in `.env`.
- **Local GPU (`PATRAM_MODE=local_transformers`, requires 20 GB+ VRAM)**:
  1. Install the pinned Patram 1.5 runtime dependencies:
     ```powershell
     cd d:\documind-ai\backend
     .\.venv\Scripts\python.exe -m pip install -r requirements-patram.txt
     ```
  2. Set `PATRAM_MODE=local_transformers` and `HF_TOKEN=hf_your_token_here` in `.env`.
- **Hugging Face Inference API (`PATRAM_MODE=hf_api`)**:
  Set `PATRAM_MODE=hf_api` and `HF_TOKEN=hf_your_token_here` in `.env`.

### 2. Backend Setup & Run

```powershell
cd d:\documind-ai\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Backend API will be available at `http://127.0.0.1:8000` (Swagger docs at `/docs`).

### 3. Frontend Setup & Run

```powershell
cd d:\documind-ai\frontend
npm install
npm run dev
```

Frontend UI will be available at `http://localhost:5173`.

---

## Running Tests

### Backend Tests (Pytest)
```powershell
cd d:\documind-ai\backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend Tests & Build (Vitest + TypeScript)
```powershell
cd d:\documind-ai\frontend
npm test
npm run build
```

---

## Quick Demo Walkthrough

1. Open `http://localhost:5173`.
2. On the **Dashboard**, click **Load Sample PDFs** (or drag-and-drop your own PDFs).
3. Click **Open AI Workspace**.
4. Ask: *"What is BharatGen Patram 1.5 designed for?"*
5. Click any `[1]` citation badge to inspect the exact supporting excerpt and rendered PDF page in the right-hand **Source Citations Panel**.
6. Ask an out-of-scope question (e.g., *"What is the recipe for chocolate cake?"*) to verify safe abstention with zero fabricated citations.
