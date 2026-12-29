import re
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import List

import pymupdf as fitz


class PDFValidationError(ValueError):
    """Raised when an uploaded file fails PDF validation."""


@dataclass
class ExtractedPage:
    page_number: int
    text: str
    word_count: int


@dataclass
class ExtractedDocument:
    title: str
    author: str
    page_count: int
    word_count: int
    pages: List[ExtractedPage]


def sanitize_filename(filename: str) -> str:
    base = Path(filename or "document.pdf").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    if not cleaned.lower().endswith(".pdf"):
        cleaned = f"{cleaned}.pdf"
    return cleaned[:160]


def validate_pdf_bytes(content: bytes, filename: str, max_size_mb: int) -> None:
    if not filename or not filename.lower().endswith(".pdf"):
        raise PDFValidationError("Only .pdf files are supported.")
    if not content:
        raise PDFValidationError("Uploaded file is empty.")
    max_bytes = max_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise PDFValidationError(f"File exceeds maximum allowed size of {max_size_mb} MB.")
    if not content.lstrip()[:5].startswith(b"%PDF-"):
        raise PDFValidationError("Invalid PDF signature. The file does not appear to be a valid PDF.")


def save_upload_file(content: bytes, original_filename: str, upload_dir: Path) -> tuple[str, str, Path]:
    doc_id = uuid.uuid4().hex
    safe_name = sanitize_filename(original_filename)
    stored_name = f"{doc_id}_{safe_name}"
    upload_dir.mkdir(parents=True, exist_ok=True)
    target_path = upload_dir / stored_name
    target_path.write_bytes(content)
    return doc_id, safe_name, target_path


def extract_pdf_pages(file_path: Path, max_pages: int = 250) -> ExtractedDocument:
    try:
        doc = fitz.open(file_path)
    except Exception as exc:
        raise PDFValidationError(f"Could not open PDF: {exc}") from exc

    try:
        if doc.is_encrypted:
            raise PDFValidationError("Encrypted or password-protected PDFs are not supported.")
        page_count = doc.page_count
        if page_count == 0:
            raise PDFValidationError("The PDF contains zero pages.")
        if page_count > max_pages:
            raise PDFValidationError(f"PDF exceeds maximum allowed page limit ({max_pages} pages).")

        metadata = doc.metadata or {}
        title = (metadata.get("title") or "").strip()
        author = (metadata.get("author") or "").strip()

        pages: List[ExtractedPage] = []
        total_words = 0

        for idx in range(page_count):
            page = doc.load_page(idx)
            raw_text = page.get_text("text") or ""
            normalized = _normalize_page_text(raw_text)
            words = len(normalized.split()) if normalized else 0
            total_words += words
            pages.append(
                ExtractedPage(
                    page_number=idx + 1,
                    text=normalized,
                    word_count=words,
                )
            )

        return ExtractedDocument(
            title=title,
            author=author,
            page_count=page_count,
            word_count=total_words,
            pages=pages,
        )
    finally:
        doc.close()


def render_page_png(file_path: Path, page_number: int, dpi: int = 144) -> bytes:
    """Render a 1-indexed PDF page as PNG bytes for source inspection or VLM inference."""
    if not file_path.exists():
        raise FileNotFoundError(f"PDF file not found: {file_path}")
    doc = fitz.open(file_path)
    try:
        if page_number < 1 or page_number > doc.page_count:
            raise ValueError(f"Page number {page_number} out of range (1..{doc.page_count}).")
        page = doc.load_page(page_number - 1)
        zoom = dpi / 72.0
        matrix = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        return pix.tobytes("png")
    finally:
        doc.close()


def _normalize_page_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
