# DocuMind AI — 3-Minute Demo Video Script & Shot List

**Target Length:** ~2 min 45 sec (under the 3:00 limit)  
**Setup Before Recording:**
- Open `http://127.0.0.1:5173` in Chrome (full screen / 1920x1080).
- Optional: have `https://github.com/abhaybhuj/documind-ai` and `d:\documind-ai\docs\DocuMind_AI_Writeup_2Page.pdf` open in two other tabs.
- Start Windows screen recording (**`Win + Alt + R`** or **OBS Studio**).

---

## Shot 1 (0:00 – 0:30) — The Problem & Solution
**On Screen:** Start on **Dashboard** (`http://127.0.0.1:5173`). Point to the KPI cards and the Upload Dropzone.

**Say:**
> "Hi, I'm Abhay, and this is **DocuMind AI**—our submission for BharatGen Hackathon Track 2: *Read, Then Retrieve*.  
> When teams search across long PDFs, reports, and policies, stuffing entire documents into a 32,768-token context window is slow, expensive, and prone to hallucinated page numbers.  
> DocuMind AI solves this with a **Read, Then Retrieve** pipeline built around **BharatGen Patram 1.5**, combining page-preserving PDF parsing, hybrid retrieval, and strict zero-hallucination abstention."

---

## Shot 2 (0:30 – 1:10) — PDF Ingestion & Document Library
**On Screen:**
1. Click **Load Sample PDFs** (or drag-and-drop `micro1_junior_machine_learning_engineer_complete_qa.pdf`).
2. Click **Document Library** in the left sidebar.
3. Click **Summary** on one document, show the automated page-level summary modal, then close it.

**Say:**
> "First, in the **Read** stage, every PDF is validated for file signature and size, extracted page-by-page with PyMuPDF, and rendered into page images for visual verification.  
> In the **Document Library**, we can inspect word counts, chunk counts, and automated page-highlighted summaries, or launch targeted Q&A on specific documents."

---

## Shot 3 (1:10 – 2:10) — Grounded Q&A, Page Citations & Abstention
**On Screen:**
1. Click **AI Workspace** in the sidebar.
2. Paste & send Question 1:
   `What is cosine similarity and how is it defined?`
3. Wait for the **Grounded Answer**, then **click the `[1]` citation pill** to open the **Source Citations Panel** on the right (showing the supporting excerpt AND the rendered PDF page image).
4. Paste & send Question 2 (out-of-scope):
   `What is the capital city of Mars and its population?`
5. Show the **Abstained — Insufficient Evidence** badge and zero citations.

**Say:**
> "In **AI Workspace**, DocuMind AI retrieves the top passages using **FAISS dense vectors plus BM25 lexical scoring**, and enforces a 24,000-token prompt budget within Patram 1.5's 32,768-token window.  
> Every answer includes clickable page citations—clicking `[1]` opens the exact supporting excerpt and the rendered PDF page image so users can verify the source in one click.  
> And when a question isn't supported by the documents—like asking for the capital of Mars—our grounding gate explicitly abstains with *'The answer was not found in the provided documents'*, fabricating zero citations."

---

## Shot 4 (2:10 – 2:45) — Analytics, Benchmark Findings & Wrap-Up
**On Screen:**
1. Click **Analytics** in the sidebar (show Grounding Rate, Safe Abstentions, Latency, Corpus Distribution).
2. Switch briefly to the **2-Page Write-Up** or **GitHub Repo** (`https://github.com/abhaybhuj/documind-ai`).

**Say:**
> "Finally, our **Analytics** dashboard tracks grounding rate, safe abstentions, and query latency in real time.  
> In our reproducible benchmark across multi-page PDFs, switching from raw text to **Structured Markdown (`pymupdf4llm`)** at the exact same 900-character chunk size improved **Recall@1 from 0.875 to 1.000** and **MRR@5 to 1.000** at just **2.35 milliseconds** per retrieval—while hybridizing FAISS with BM25 restored **100% abstention accuracy** where BM25 alone scored zero.  
> Thank you—the full code, tests, and Colab/Kaggle Patram 1.5 notebooks are live on GitHub."
