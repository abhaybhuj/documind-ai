import re
from typing import List

import pymupdf as fitz
from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile, status

from app.models.schemas import (
    AnalyticsOut,
    ChatRequest,
    ChatResponse,
    ConversationDetailOut,
    ConversationOut,
    DocumentDetailOut,
    DocumentOut,
    DocumentSummaryOut,
    HealthOut,
)
from app.services.pdf_service import PDFValidationError, render_page_png
from app.services.rag_service import RAGService
from app.services.summary_service import generate_document_summary

router = APIRouter(prefix="/api", tags=["documind"])


def get_rag_service(request: Request) -> RAGService:
    return request.app.state.rag_service


@router.get("/health", response_model=HealthOut)
def health(request: Request, rag: RAGService = Depends(get_rag_service)) -> HealthOut:
    settings = request.app.state.settings
    analytics = rag.get_analytics()
    return HealthOut(
        status="ok",
        app_name=settings.APP_NAME,
        patram_mode=settings.PATRAM_MODE,
        patram_model_id=settings.PATRAM_MODEL_ID,
        embedding_provider=settings.EMBEDDING_PROVIDER,
        documents_count=analytics.total_documents,
        chunks_count=analytics.total_chunks,
    )


@router.post("/documents/upload", response_model=List[DocumentOut], status_code=status.HTTP_201_CREATED)
async def upload_documents(
    files: List[UploadFile] = File(...),
    rag: RAGService = Depends(get_rag_service),
) -> List[DocumentOut]:
    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")

    results: List[DocumentOut] = []
    for file in files:
        content = await file.read()
        try:
            doc = rag.ingest_pdf(content, file.filename or "document.pdf")
            results.append(doc)
        except PDFValidationError as exc:
            raise HTTPException(status_code=400, detail=f"{file.filename}: {exc}") from exc
    return results


@router.get("/documents", response_model=List[DocumentOut])
def list_documents(rag: RAGService = Depends(get_rag_service)) -> List[DocumentOut]:
    return rag.list_documents()


@router.get("/documents/{document_id}", response_model=DocumentDetailOut)
def get_document(document_id: str, rag: RAGService = Depends(get_rag_service)) -> DocumentDetailOut:
    doc = rag.get_document_detail(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return doc


@router.get("/documents/{document_id}/summary", response_model=DocumentSummaryOut)
def get_document_summary(
    request: Request,
    document_id: str,
    rag: RAGService = Depends(get_rag_service),
) -> DocumentSummaryOut:
    doc = rag.get_document_detail(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    overview, key_points = generate_document_summary(
        doc.filename, [(p.page_number, p.text) for p in doc.pages]
    )
    settings = request.app.state.settings
    return DocumentSummaryOut(
        document_id=doc.id,
        filename=doc.filename,
        summary=doc.summary or overview,
        key_points=key_points,
        page_count=doc.page_count,
        word_count=doc.word_count,
        model_used=settings.PATRAM_MODEL_ID if settings.PATRAM_MODE != "demo" else "Patram-1.5-Grounded-Demo",
    )


@router.get("/documents/{document_id}/pages/{page_number}/image")
def get_page_image(
    document_id: str,
    page_number: int,
    rag: RAGService = Depends(get_rag_service),
) -> Response:
    file_path = rag.get_document_file_path(document_id)
    if not file_path or not file_path.exists():
        raise HTTPException(status_code=404, detail="Document PDF file not found.")
    try:
        png_bytes = render_page_png(file_path, page_number, dpi=144)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return Response(content=png_bytes, media_type="image/png")


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: str, rag: RAGService = Depends(get_rag_service)) -> Response:
    deleted = rag.delete_document(document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, rag: RAGService = Depends(get_rag_service)) -> ChatResponse:
    return rag.answer_question(req)


@router.get("/conversations", response_model=List[ConversationOut])
def list_conversations(rag: RAGService = Depends(get_rag_service)) -> List[ConversationOut]:
    return rag.list_conversations()


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailOut)
def get_conversation(
    conversation_id: str, rag: RAGService = Depends(get_rag_service)
) -> ConversationDetailOut:
    conv = rag.get_conversation(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conv


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(conversation_id: str, rag: RAGService = Depends(get_rag_service)) -> Response:
    deleted = rag.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/analytics", response_model=AnalyticsOut)
def analytics(rag: RAGService = Depends(get_rag_service)) -> AnalyticsOut:
    return rag.get_analytics()


@router.post("/samples/load", response_model=List[DocumentOut])
def load_sample_documents(rag: RAGService = Depends(get_rag_service)) -> List[DocumentOut]:
    existing_names = {d.original_filename for d in rag.list_documents()}
    samples = [
        (
            "BharatGen_Patram_1_5_Overview.pdf",
            [
                (
                    "BharatGen Patram 1.5 Technical Brief\n\n"
                    "Patram 1.5 (bharatgenai/Patram1.5-7B) is a 7-billion parameter vision-language "
                    "foundation model engineered for complex document understanding. "
                    "It supports multilingual and code-mixed Indian documents, dense tables, charts, "
                    "and prompt-controlled OCR 3.0 extraction."
                ),
                (
                    "Grounding, Abstention, and Deployment\n\n"
                    "A core design principle of Patram 1.5 is strict evidence grounding and abstention: "
                    "when a requested fact is absent or ambiguous on the document page, the model "
                    "abstains rather than hallucinating. Patram 1.5 can be served via Hugging Face "
                    "Inference API or self-hosted with vLLM exposing an OpenAI-compatible /v1/chat/completions endpoint."
                ),
            ],
        ),
        (
            "DocuMind_Enterprise_Policy.pdf",
            [
                (
                    "DocuMind AI Data Retention & Security Policy\n\n"
                    "All uploaded PDF documents are validated for file signature (%PDF-), encrypted PDF "
                    "rejection, and maximum size limits of 25 MB. Documents are stored locally with UUID "
                    "prefixes and sanitized filenames to prevent path traversal attacks."
                ),
                (
                    "Retrieval & Citation Standards\n\n"
                    "Every AI-generated response must include verifiable page-level citations showing the "
                    "source document name, exact page number, and supporting excerpt. Hybrid retrieval "
                    "combines FAISS dense vector search with BM25 lexical scoring at alpha=0.65."
                ),
            ],
        ),
    ]

    loaded: List[DocumentOut] = []
    for filename, page_texts in samples:
        if filename in existing_names:
            continue
        pdf_bytes = _build_pdf_bytes(title=re.sub(r"\.pdf$", "", filename), pages=page_texts)
        loaded.append(rag.ingest_pdf(pdf_bytes, filename))

    if not loaded:
        return [d for d in rag.list_documents() if d.original_filename in {s[0] for s in samples}]
    return loaded


def _build_pdf_bytes(title: str, pages: List[str]) -> bytes:
    doc = fitz.open()
    doc.set_metadata({"title": title, "author": "DocuMind AI Sample Generator"})
    for idx, content in enumerate(pages, start=1):
        page = doc.new_page(width=595, height=842)
        rect = fitz.Rect(50, 50, 545, 792)
        header = f"{title} — Page {idx}\n{'=' * 48}\n\n"
        page.insert_textbox(rect, header + content, fontsize=11, fontname="helv")
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes
