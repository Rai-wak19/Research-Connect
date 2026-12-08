import uuid
from unittest.mock import AsyncMock, patch
from app.tests.conftest import make_auth_headers


MOCK_PAPERS = [
    {
        "external_id": "W9001",
        "source": "openalex",
        "doi": "10.1000/nlp.2024.1",
        "title": "Retrieval-Augmented Generation for Scientific Literature",
        "abstract": "We study dense retrieval for biomedical question answering and note domain shift limitations.",
        "publication_year": 2024,
        "venue": "ACL",
        "publication_type": "proceedings-article",
        "fields_of_study": ["Natural Language Processing", "Information Retrieval"],
        "citation_count": 85,
        "is_open_access": True,
        "open_access_url": "https://example.org/rag.pdf",
        "source_url": "https://openalex.org/W9001",
        "referenced_dois": [],
        "authors": [{"author_name": "Elena Rostova", "institution": "MIT", "position": 0}],
        "raw_metadata": {},
    },
    {
        "external_id": "W9002",
        "source": "openalex",
        "doi": "10.1000/nlp.2025.2",
        "title": "Citation Grounding in Academic Language Models",
        "abstract": "Evaluates factual citation faithfulness in scientific summarization.",
        "publication_year": 2025,
        "venue": "EMNLP",
        "publication_type": "proceedings-article",
        "fields_of_study": ["Natural Language Processing", "Information Retrieval"],
        "citation_count": 30,
        "is_open_access": True,
        "open_access_url": "https://example.org/cite.pdf",
        "source_url": "https://openalex.org/W9002",
        "referenced_dois": ["10.1000/nlp.2024.1"],
        "authors": [{"author_name": "Marcus Vance", "institution": "Stanford University", "position": 0}],
        "raw_metadata": {},
    },
]


def test_recommendations_knowledge_graph_and_proposals(client):
    uid = uuid.uuid4()
    headers = make_auth_headers(uid, "intel@uni.edu", "Intel Researcher")

    client.post(
        "/api/v1/profiles/me/onboarding",
        headers=headers,
        json={
            "full_name": "Intel Researcher",
            "academic_role": "Postgraduate Researcher",
            "research_interests": ["Natural Language Processing", "Information Retrieval"],
            "areas_of_specialization": ["Scientific Summarization"],
        },
    )

    with (
        patch("app.integrations.openalex.OpenAlexClient.search_works", new=AsyncMock(return_value=MOCK_PAPERS)),
        patch("app.integrations.crossref.CrossrefClient.search_works", new=AsyncMock(return_value=[])),
        patch("app.integrations.semantic_scholar.SemanticScholarClient.search_works", new=AsyncMock(return_value=[])),
    ):
        search_res = client.get("/api/v1/papers/search?q=scientific+retrieval", headers=headers).json()
        assert len(search_res["results"]) >= 2

        # Recommendations should return real papers with reasons
        recs = client.get("/api/v1/research/recommendations", headers=headers).json()
        assert len(recs) >= 1
        assert "reason" in recs[0]
        rec_paper_id = recs[0]["paper"]["id"]

        # Dismiss recommendation
        client.post(f"/api/v1/research/recommendations/{rec_paper_id}/dismiss", headers=headers)
        recs_after = client.get("/api/v1/research/recommendations", headers=headers).json()
        assert all(r["paper"]["id"] != rec_paper_id for r in recs_after)

    # Knowledge graph must represent real nodes and both citation + inferred topic edges
    kg = client.get("/api/v1/research/knowledge-graph", headers=headers).json()
    assert kg["stats"]["papers_count"] >= 2
    cites_edges = [e for e in kg["edges"] if e["relationship"] == "cites"]
    assert len(cites_edges) >= 1
    assert cites_edges[0]["is_inferred"] is False

    # Manual proposal draft works even when AI is unconfigured
    prop = client.post(
        "/api/v1/research/proposals/manual",
        headers=headers,
        json={
            "research_topic": "Citation Grounding in Scientific RAG",
            "research_problem": "LLMs sometimes misattribute citations.",
            "research_objectives": "Evaluate retrieval precision and citation verification.",
            "research_field": "Natural Language Processing",
        },
    )
    assert prop.status_code == 200
    assert "human academic review" in prop.json()["review_notice"].lower()

