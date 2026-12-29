import pymupdf as fitz
import pytest

from app.services.chunking import chunk_document_pages
from app.services.pdf_service import (
    PDFValidationError,
    extract_pdf_pages,
    render_page_png,
    sanitize_filename,
    validate_pdf_bytes,
)


def make_test_pdf(pages_text: list[str]) -> bytes:
    doc = fitz.open()
    doc.set_metadata({"title": "Test Spec", "author": "DocuMind Tester"})
    for text in pages_text:
        page = doc.new_page()
        page.insert_textbox(fitz.Rect(50, 50, 540, 780), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def test_validate_pdf_rejects_invalid_inputs():
    with pytest.raises(PDFValidationError, match="Only .pdf"):
        validate_pdf_bytes(b"%PDF-1.4", "notes.txt", max_size_mb=5)

    with pytest.raises(PDFValidationError, match="empty"):
        validate_pdf_bytes(b"", "empty.pdf", max_size_mb=5)

    with pytest.raises(PDFValidationError, match="signature"):
        validate_pdf_bytes(b"NOT_A_PDF_FILE", "fake.pdf", max_size_mb=5)

    with pytest.raises(PDFValidationError, match="maximum allowed size"):
        validate_pdf_bytes(b"%PDF-1.4" + b"0" * (2 * 1024 * 1024), "big.pdf", max_size_mb=1)


def test_sanitize_filename():
    assert sanitize_filename("../../secret/my report (v1).pdf") == "my_report__v1_.pdf"


def test_extract_pdf_pages_and_render_png(tmp_path):
    pdf_bytes = make_test_pdf([
        "Page one discusses BharatGen Patram 1.5 visual document understanding.",
        "Page two covers FAISS hybrid retrieval and BM25 lexical scoring.",
    ])
    pdf_path = tmp_path / "sample.pdf"
    pdf_path.write_bytes(pdf_bytes)

    extracted = extract_pdf_pages(pdf_path, max_pages=10)
    assert extracted.page_count == 2
    assert extracted.title == "Test Spec"
    assert extracted.author == "DocuMind Tester"
    assert extracted.pages[0].page_number == 1
    assert "Patram 1.5" in extracted.pages[0].text
    assert extracted.pages[1].page_number == 2
    assert "FAISS" in extracted.pages[1].text

    png = render_page_png(pdf_path, 1, dpi=96)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"


def test_chunk_document_pages_preserves_page_metadata():
    long_p1 = " ".join([f"Sentence {i} about retrieval augmented generation and citations." for i in range(30)])
    pdf_bytes = make_test_pdf([long_p1, "Short second page about security."])

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    from app.services.pdf_service import ExtractedPage
    pages = [
        ExtractedPage(page_number=1, text=doc.load_page(0).get_text("text").strip(), word_count=100),
        ExtractedPage(page_number=2, text=doc.load_page(1).get_text("text").strip(), word_count=5),
    ]
    doc.close()

    chunks = chunk_document_pages("doc-1", pages, chunk_size_chars=400, chunk_overlap_chars=80)
    assert len(chunks) >= 3
    assert any(c.page_number == 1 for c in chunks)
    assert chunks[-1].page_number == 2
    assert all(c.document_id == "doc-1" for c in chunks)
