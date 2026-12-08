import uuid
from unittest.mock import AsyncMock, patch
import pymupdf

from app.integrations.llm_provider import LLMResponse
from app.tests.conftest import make_auth_headers


def _make_sample_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _make_blank_scanned_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    doc.new_page()
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_pdf_validation_extraction_and_rag_qa(client):
    uid1 = uuid.uuid4()
    uid2 = uuid.uuid4()
    h1 = make_auth_headers(uid1, "owner@uni.edu", "PDF Owner")
    h2 = make_auth_headers(uid2, "other@uni.edu", "Other User")

    # Reject non-PDF file
    bad_resp = client.post(
        "/api/v1/documents/upload",
        headers=h1,
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert bad_resp.status_code == 400

    # Handle blank/scanned PDF gracefully
    scanned_bytes = _make_blank_scanned_pdf_bytes()
    scanned_resp = client.post(
        "/api/v1/documents/upload",
        headers=h1,
        files={"file": ("scanned.pdf", scanned_bytes, "application/pdf")},
    )
    assert scanned_resp.status_code == 201
    assert scanned_resp.json()["extraction_status"] == "needs_ocr"

    # Upload real text PDF
    paper_text = (
        "1. Introduction\n"
        "This paper investigates federated learning for clinical diagnostics in rural hospitals.\n\n"
        "2. Methodology\n"
        "We trained a lightweight ResNet-18 architecture using FedAvg across 12 hospital nodes.\n"
        "The dataset consisted of 4,200 de-identified chest radiographs.\n\n"
        "3. Limitations\n"
        "The primary limitation is class imbalance for rare pulmonary conditions.\n"
    )
    pdf_bytes = _make_sample_pdf_bytes(paper_text)
    up_resp = client.post(
        "/api/v1/documents/upload",
        headers=h1,
        files={"file": ("federated_paper.pdf", pdf_bytes, "application/pdf")},
    )
    assert up_resp.status_code == 201
    doc_data = up_resp.json()
    assert doc_data["extraction_status"] == "extracted"
    assert doc_data["chunk_count"] >= 1
    doc_id = doc_data["id"]

    # Unauthorized user cannot access private document
    forbidden = client.get(f"/api/v1/documents/{doc_id}", headers=h2)
    assert forbidden.status_code == 404

    # Without LLM configured, analysis returns clear 503 instead of fake output
    no_llm = client.post(
        "/api/v1/documents/analyze",
        headers=h1,
        json={"document_id": doc_id},
    )
    assert no_llm.status_code == 503

    # Q&A with unmatching query refuses to fabricate citations
    no_match_qa = client.post(
        f"/api/v1/documents/{doc_id}/ask",
        headers=h1,
        json={"question": "What quantum superconductor temperatures were recorded?"},
    )
    assert no_match_qa.status_code == 200
    assert no_match_qa.json()["citations"] == []
    assert "No supporting passages" in no_match_qa.json()["answer"]

    # Q&A with matching query + configured mock LLM returns grounded citations
    mock_json = (
        {"answer": "The study uses FedAvg with ResNet-18 across 12 hospital nodes [Page 1, Section: 2. Methodology]."},
        "openai",
        "gpt-4o-mini",
    )
    with (
        patch("app.integrations.llm_provider.LLMProvider.is_available", return_value=True),
        patch("app.integrations.llm_provider.LLMProvider.generate_json", new=AsyncMock(return_value=mock_json)),
    ):
        qa_resp = client.post(
            f"/api/v1/documents/{doc_id}/ask",
            headers=h1,
            json={"question": "What methodology and architecture does this paper use?"},
        )
        assert qa_resp.status_code == 200
        qa_body = qa_resp.json()
        assert len(qa_body["citations"]) >= 1
        assert qa_body["citations"][0]["page_number"] == 1