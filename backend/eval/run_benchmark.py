r"""
Reproducible RAG & Document-Reading Benchmark Harness for DocuMind AI
(BharatGen Hackathon Track 2: Read, Then Retrieve).

Compares:
1. Retrieval Modes: Dense-only (alpha=1.0) vs. Sparse BM25-only (alpha=0.0) vs. Hybrid (alpha=0.65)
2. Chunking Strategies: Page-level vs. Sentence-aware 900-char overlapping vs. Compact 450-char chunks
3. Measures: Page Recall@1, Page Recall@5, MRR, Abstention Accuracy, and Avg Latency (ms)

Usage:
    cd d:\documind-ai\backend
    .\.venv\Scripts\python.exe -m eval.run_benchmark
"""

import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, List

import pymupdf as fitz
import pymupdf4llm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.chunking import chunk_document_pages
from app.services.embeddings import LocalHashNgramEmbeddingProvider
from app.services.patram_adapter import DemoPatramAdapter
from app.services.pdf_service import ExtractedPage, extract_pdf_pages
from app.services.vector_store import HybridVectorStore, IndexedChunk


def _build_sample_docs(use_markdown_reader: bool = False) -> Dict[str, List[ExtractedPage]]:
    docs: Dict[str, List[ExtractedPage]] = {}
    samples = {
        "BharatGen_Patram_1_5_Overview.pdf": [
            (
                "BharatGen Patram 1.5 Technical Brief. "
                "Patram 1.5 (bharatgenai/Patram1.5-7B) is a 7B vision-language foundation model "
                "for visual document understanding, multilingual and code-mixed documents, tables, and charts."
            ),
            (
                "Grounding and Abstention. "
                "Patram 1.5 abstains rather than hallucinating when evidence is missing or ambiguous on the page."
            ),
        ],
        "DocuMind_Enterprise_Policy.pdf": [
            (
                "DocuMind AI Security Policy. "
                "Uploaded PDFs are validated for %PDF- signature and a maximum allowed file size of 25 MB."
            ),
            (
                "Retrieval Standards. "
                "Hybrid retrieval combines FAISS dense vector search with BM25 lexical scoring at alpha=0.65."
            ),
        ],
    }
    for name, page_texts in samples.items():
        docs[name] = [
            ExtractedPage(page_number=i, text=t, word_count=len(t.split()))
            for i, t in enumerate(page_texts, start=1)
        ]

    real_pdf = Path(r"C:\Users\ADMIN\Downloads\micro1_junior_machine_learning_engineer_complete_qa.pdf")
    if real_pdf.exists():
        if use_markdown_reader:
            md_pages = pymupdf4llm.to_markdown(str(real_pdf), page_chunks=True)
            docs[real_pdf.name] = [
                ExtractedPage(
                    page_number=int(p.get("metadata", {}).get("page_number") or idx),
                    text=p["text"],
                    word_count=len(p["text"].split()),
                )
                for idx, p in enumerate(md_pages, start=1)
            ]
        else:
            extracted = extract_pdf_pages(real_pdf, max_pages=100)
            docs[real_pdf.name] = extracted.pages

    return docs


def evaluate_config(
    eval_items: List[dict],
    docs: Dict[str, List[ExtractedPage]],
    chunk_size: int,
    chunk_overlap: int,
    hybrid_alpha: float,
) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        embedder = LocalHashNgramEmbeddingProvider(dim=384)
        store = HybridVectorStore(index_dir=Path(tmp), embedding_provider=embedder)
        patram = DemoPatramAdapter()

        all_chunks: List[IndexedChunk] = []
        for doc_name, pages in docs.items():
            chunks = chunk_document_pages(
                document_id=doc_name,
                pages=pages,
                chunk_size_chars=chunk_size,
                chunk_overlap_chars=chunk_overlap,
            )
            for c in chunks:
                all_chunks.append(
                    IndexedChunk(
                        chunk_id=c.id,
                        document_id=doc_name,
                        document_name=doc_name,
                        page_number=c.page_number,
                        content=c.content,
                    )
                )
        store.add_chunks(all_chunks)

        answerable_total = 0
        recall_at_1 = 0
        recall_at_5 = 0
        mrr_sum = 0.0
        unanswerable_total = 0
        abstention_correct = 0
        latencies: List[float] = []

        for item in eval_items:
            if item["expected_doc"] and item["expected_doc"] not in docs:
                continue

            t0 = time.perf_counter()
            retrieved = store.search(
                query=item["query"],
                top_k=5,
                hybrid_alpha=hybrid_alpha,
            )
            evidence = [c for c in retrieved if c.score >= 0.12]
            gen = patram.generate_grounded_answer(item["query"], evidence, {})
            latencies.append((time.perf_counter() - t0) * 1000)

            if item["answerable"]:
                answerable_total += 1
                target = (item["expected_doc"], item["expected_page"])
                hits = [(c.document_name, c.page_number) for c in retrieved]
                if hits and hits[0] == target:
                    recall_at_1 += 1
                if target in hits:
                    recall_at_5 += 1
                    rank = hits.index(target) + 1
                    mrr_sum += 1.0 / rank
            else:
                unanswerable_total += 1
                if gen.abstained:
                    abstention_correct += 1

        return {
            "chunks": len(all_chunks),
            "answerable_n": answerable_total,
            "recall@1": round(recall_at_1 / max(1, answerable_total), 3),
            "recall@5": round(recall_at_5 / max(1, answerable_total), 3),
            "mrr@5": round(mrr_sum / max(1, answerable_total), 3),
            "abstention_acc": round(abstention_correct / max(1, unanswerable_total), 3),
            "avg_latency_ms": round(sum(latencies) / max(1, len(latencies)), 2),
        }


def main() -> None:
    eval_path = Path(__file__).parent / "sample_eval_set.json"
    eval_items = json.loads(eval_path.read_text(encoding="utf-8"))
    docs_raw = _build_sample_docs(use_markdown_reader=False)
    docs_md = _build_sample_docs(use_markdown_reader=True)

    configs = [
        ("Raw Text | Dense-Only (FAISS, 900c)", docs_raw, 900, 150, 1.0),
        ("Raw Text | Sparse-Only (BM25, 900c)", docs_raw, 900, 150, 0.0),
        ("Raw Text | Hybrid (0.65 FAISS + 0.35 BM25, 900c)", docs_raw, 900, 150, 0.65),
        ("Structured Markdown (pymupdf4llm) | Hybrid (900c)", docs_md, 900, 150, 0.65),
        ("Raw Text | Hybrid Compact (450c)", docs_raw, 450, 80, 0.65),
        ("Raw Text | Hybrid Page-Level (4000c)", docs_raw, 4000, 0, 0.65),
    ]

    print(f"Loaded {len(docs_raw)} documents for evaluation.\n")
    print("| Configuration | Chunks | Recall@1 | Recall@5 | MRR@5 | Abstain Acc | Latency (ms) |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for name, docs_set, csize, cover, alpha in configs:
        res = evaluate_config(eval_items, docs_set, csize, cover, alpha)
        print(
            f"| {name} | {res['chunks']} | {res['recall@1']:.3f} | {res['recall@5']:.3f} "
            f"| {res['mrr@5']:.3f} | {res['abstention_acc']:.3f} | {res['avg_latency_ms']:.2f} |"
        )


if __name__ == "__main__":
    main()
