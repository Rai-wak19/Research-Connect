import uuid
from unittest.mock import AsyncMock, patch
from app.tests.conftest import make_auth_headers


MOCK_OPENALEX_PAPER = {
    "external_id": "W123456789",
    "source": "openalex",
    "doi": "10.1000/crop.2025.001",
    "title": "Deep Learning for Automated Crop Disease Detection",
    "abstract": "We evaluate convolutional vision transformers on leaf pathology datasets.",
    "publication_year": 2025,
    "publication_date": "2025-03-10",
    "venue": "Computers and Electronics in Agriculture",
    "publication_type": "article",
    "fields_of_study": ["Machine Learning", "Plant Pathology"],
    "citation_count": 42,
    "is_open_access": True,
    "open_access_url": "https://example.org/paper.pdf",
    "source_url": "https://openalex.org/W123456789",
    "referenced_dois": [],
    "authors": [
        {"author_name": "Jane Doe", "institution": "Wageningen University", "position": 0},
        {"author_name": "John Smith", "institution": "ETH Zurich", "position": 1},
    ],
    "raw_metadata": {},
}


def test_search_save_collections_and_citations(client):
    uid = uuid.uuid4()
    headers = make_auth_headers(uid, "researcher@uni.edu", "Test Scholar")

    with (
        patch("app.integrations.openalex.OpenAlexClient.search_works", new=AsyncMock(return_value=[MOCK_OPENALEX_PAPER])),
        patch("app.integrations.crossref.CrossrefClient.search_works", new=AsyncMock(return_value=[])),
        patch("app.integrations.semantic_scholar.SemanticScholarClient.search_works", new=AsyncMock(return_value=[])),
    ):
        resp = client.get("/api/v1/papers/search?q=crop+diseases", headers=headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["search_mode"] == "keyword_fallback"
        assert body["semantic_available"] is False
        assert len(body["results"]) >= 1
        paper_id = body["results"][0]["id"]

    # Save paper
    save_resp = client.post(f"/api/v1/papers/{paper_id}/save", headers=headers)
    assert save_resp.status_code == 200

    saved_list = client.get("/api/v1/papers/saved", headers=headers).json()
    assert any(p["id"] == paper_id for p in saved_list)

    # Create collection & add paper
    col_resp = client.post(
        "/api/v1/papers/collections",
        headers=headers,
        json={"name": "Agri-AI Reading List", "description": "Core vision papers"},
    )
    assert col_resp.status_code == 201
    col_id = col_resp.json()["id"]

    add_resp = client.post(f"/api/v1/papers/collections/{col_id}/papers/{paper_id}", headers=headers)
    assert add_resp.status_code == 200

    cols = client.get("/api/v1/papers/collections", headers=headers).json()
    assert len(cols) == 1
    assert cols[0]["paper_count"] == 1

    # Export APA, IEEE, BibTeX
    apa = client.get(f"/api/v1/papers/{paper_id}/citation?fmt=apa").json()
    assert "Doe, J." in apa["citation"]
    assert "10.1000/crop.2025.001" in apa["citation"]

    bib = client.get(f"/api/v1/papers/{paper_id}/citation?fmt=bibtex").json()
    assert "@article{" in bib["citation"]
    assert "Jane Doe and John Smith" in bib["citation"]

    # Unsave
    del_resp = client.delete(f"/api/v1/papers/{paper_id}/save", headers=headers)
    assert del_resp.status_code == 200
