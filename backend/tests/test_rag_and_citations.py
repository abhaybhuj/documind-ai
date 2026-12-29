import pymupdf as fitz
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def _build_pdf(pages: list[str]) -> bytes:
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        page.insert_textbox(fitz.Rect(50, 50, 540, 780), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture()
def client(tmp_path):
    settings = Settings(
        DATA_DIR=tmp_path / "data",
        UPLOAD_DIR=tmp_path / "data" / "uploads",
        INDEX_DIR=tmp_path / "data" / "indices",
        SQLITE_DB_PATH=tmp_path / "data" / "documind.db",
        PATRAM_MODE="demo",
    )
    app = create_app(custom_settings=settings)
    with TestClient(app) as test_client:
        yield test_client


def test_health_and_empty_analytics(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["patram_mode"] == "demo"

    analytics = client.get("/api/analytics").json()
    assert analytics["total_documents"] == 0
    assert analytics["total_queries"] == 0


def test_upload_rag_citations_abstention_and_deletion(client):
    pdf_a = _build_pdf([
        "Project Orion uses a 48V lithium battery pack with a peak range of 320 kilometers.",
        "Thermal management relies on dual liquid cooling loops rated for 55 degrees Celsius.",
    ])
    pdf_b = _build_pdf([
        "DocuMind AI supports multilingual PDF retrieval and page-level citations.",
    ])

    up_resp = client.post(
        "/api/documents/upload",
        files=[
            ("files", ("orion_spec.pdf", pdf_a, "application/pdf")),
            ("files", ("documind_guide.pdf", pdf_b, "application/pdf")),
        ],
    )
    assert up_resp.status_code == 201
    docs = up_resp.json()
    assert len(docs) == 2
    orion_doc = next(d for d in docs if d["original_filename"] == "orion_spec.pdf")
    assert orion_doc["status"] == "ready"
    assert orion_doc["page_count"] == 2

    chat_resp = client.post(
        "/api/chat",
        json={"query": "What thermal management liquid cooling loop temperature rating is used?", "document_ids": [orion_doc["id"]]},
    )
    assert chat_resp.status_code == 200
    chat_data = chat_resp.json()
    assert chat_data["grounded"] is True
    assert chat_data["abstained"] is False
    assert "liquid cooling" in chat_data["answer"].lower()
    assert len(chat_data["citations"]) >= 1
    assert chat_data["citations"][0]["document_id"] == orion_doc["id"]
    assert chat_data["citations"][0]["page_number"] == 2

    img_resp = client.get(f"/api/documents/{orion_doc['id']}/pages/2/image")
    assert img_resp.status_code == 200
    assert img_resp.headers["content-type"] == "image/png"

    sum_resp = client.get(f"/api/documents/{orion_doc['id']}/summary")
    assert sum_resp.status_code == 200
    assert sum_resp.json()["page_count"] == 2

    abstain_resp = client.post(
        "/api/chat",
        json={
            "query": "What is the recipe for chocolate lava cake with strawberries?",
            "conversation_id": chat_data["conversation_id"],
        },
    )
    assert abstain_resp.status_code == 200
    abstain_data = abstain_resp.json()
    assert abstain_data["abstained"] is True
    assert abstain_data["grounded"] is False
    assert abstain_data["citations"] == []
    assert "not found in the provided documents" in abstain_data["answer"].lower()

    conv_resp = client.get(f"/api/conversations/{chat_data['conversation_id']}")
    assert conv_resp.status_code == 200
    assert len(conv_resp.json()["messages"]) == 4

    del_resp = client.delete(f"/api/documents/{orion_doc['id']}")
    assert del_resp.status_code == 204
    assert client.get(f"/api/documents/{orion_doc['id']}").status_code == 404


def test_load_sample_documents_endpoint(client):
    resp = client.post("/api/samples/load")
    assert resp.status_code == 200
    samples = resp.json()
    assert len(samples) == 2
    assert all(d["status"] == "ready" for d in samples)


def test_grounded_prompt_respects_32k_context_budget():
    from app.services.patram_adapter import _estimate_tokens, build_grounded_prompt
    from app.services.vector_store import RetrievedChunk

    huge_chunks = [
        RetrievedChunk(
            chunk_id=f"c{i}",
            document_id="d1",
            document_name="huge.pdf",
            page_number=i,
            content="word " * 10000,
            score=0.9,
            semantic_score=0.9,
            keyword_score=0.9,
        )
        for i in range(1, 6)
    ]
    prompt = build_grounded_prompt("Summarize key points", huge_chunks, max_prompt_tokens=24000)
    assert _estimate_tokens(prompt) <= 24100
    assert "[1] Document: huge.pdf | Page 1" in prompt
