# DocuMind AI — 3-Minute Hackathon Video Script

- **0:00–0:30 | The Problem**: Show a 13-page technical PDF. Explain why stuffing long PDFs into a 32K context window fails—high cost, slow latency, and hallucinated page numbers.
- **0:30–1:15 | Architecture ("Read, Then Retrieve")**: Show the architecture diagram. Explain how DocuMind AI extracts and renders every page, indexes sentence-aware chunks into FAISS + BM25, and routes top evidence + rendered page images to **BharatGen Patram 1.5 (`bharatgenai/Patram1.5-7B`)**.
- **1:15–2:15 | Live Product Demo**:
  1. Open `http://localhost:5173`, upload PDFs (or click **Load Sample PDFs**).
  2. Ask a targeted question in **AI Workspace** -> show **Grounded Answer** and click `[1]` to reveal the exact excerpt + rendered PDF page image in the **Source Citations Panel**.
  3. Ask an out-of-scope question -> show **Abstained — Insufficient Evidence** with zero fabricated citations.
- **2:15–3:00 | Benchmark Findings & Impact**: Show the evaluation table comparing Dense-only, BM25-only, Whole-page vs. 900-char chunking, and Hybrid Retrieval (`Recall@1`, `MRR@5`, `Abstention Accuracy`). Close with impact for multilingual Indian document workflows.
