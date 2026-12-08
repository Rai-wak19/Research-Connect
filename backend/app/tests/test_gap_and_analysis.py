import uuid
from unittest.mock import AsyncMock, patch
import pymupdf
from app.tests.conftest import make_auth_headers


def _make_pdf(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    out = doc.tobytes()
    doc.close()
    return out


def test_paper_analysis_and_gap_discovery(client):
    uid = uuid.uuid4()
    headers = make_auth_headers(uid, "gap@uni.edu", "Dr. Gap Explorer")

    pdf_bytes = _make_pdf(
        "Abstract\nWe propose a graph neural network for molecular property prediction.\n"
        "Results\nOur model achieves 0.91 AUROC on MoleculeNet.\n"
        "Limitations\nEvaluation was limited to small organic molecules."
    )
    up = client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("gnn_mol.pdf", pdf_bytes, "application/pdf")},
    )
    assert up.status_code == 201
    doc_id = up.json()["id"]

    mock_analysis = (
        {
            "short_summary": "Evaluates a GNN on MoleculeNet benchmarks.",
            "detailed_summary": "The authors train a graph neural network on molecular graphs.",
            "research_problem": "Accurate molecular property prediction.",
            "research_objectives": ["Predict molecular properties using graph representations."],
            "methodology": "Graph neural network evaluated on MoleculeNet.",
            "dataset_info": "MoleculeNet benchmark",
            "main_findings": ["Achieved 0.91 AUROC on MoleculeNet."],
            "contributions": ["Graph architecture for small organic molecules."],
            "limitations": ["Evaluation limited to small organic molecules."],
            "future_directions": ["Test on macromolecules and peptides."],
            "keywords": ["GNN", "MoleculeNet"],
            "paper_stated_facts": ["Model achieved 0.91 AUROC on MoleculeNet."],
            "ai_interpretations": ["Scaling to larger biomolecules remains an open engineering challenge."],
        },
        "gemini",
        "gemini-2.0-flash",
    )

    with (
        patch("app.integrations.llm_provider.LLMProvider.is_available", return_value=True),
        patch("app.integrations.llm_provider.LLMProvider.generate_json", new=AsyncMock(return_value=mock_analysis)),
    ):
        res = client.post("/api/v1/documents/analyze", headers=headers, json={"document_id": doc_id})
        assert res.status_code == 200
        body = res.json()
        assert body["provider_used"] == "gemini"
        assert len(body["paper_stated_facts"]) == 1
        assert len(body["ai_interpretations"]) == 1

    # Gap discovery returns qualified disclaimer and supporting papers
    mock_gap = (
        {
            "recurring_themes": ["Graph representations for molecules"],
            "common_methodologies": ["Message passing neural networks"],
            "frequently_studied_problems": ["Toxicity prediction"],
            "stated_limitations": ["Small dataset sizes"],
            "potential_gaps": [
                {
                    "direction": "Macromolecular generalization",
                    "explanation": "Retrieved papers focus predominantly on small organic molecules.",
                    "supporting_paper_indices": [0],
                    "evidence_from_literature": "Retrieved sample centers on MoleculeNet small molecules.",
                    "relevant_limitations": ["Limited to small organic molecules"],
                    "suggested_research_question": "How well do equivariant GNNs transfer from small molecules to peptides?",
                    "potential_methodology": "Cross-scale pretraining and ablation study.",
                    "evidence_strength": "exploratory",
                }
            ],
            "recommended_paper_indices": [0],
        },
        "gemini",
        "gemini-2.0-flash",
    )
    mock_paper = [
        {
            "external_id": "W777",
            "source": "openalex",
            "doi": "10.1000/mol.2025",
            "title": "Molecular Graphs Review",
            "abstract": "Small organic molecules benchmark.",
            "publication_year": 2025,
            "fields_of_study": ["Cheminformatics"],
            "citation_count": 12,
            "is_open_access": True,
            "authors": [{"author_name": "Ada Lovelace", "position": 0}],
            "referenced_dois": [],
            "raw_metadata": {},
        }
    ]
    with (
        patch("app.integrations.openalex.OpenAlexClient.search_works", new=AsyncMock(return_value=mock_paper)),
        patch("app.integrations.crossref.CrossrefClient.search_works", new=AsyncMock(return_value=[])),
        patch("app.integrations.semantic_scholar.SemanticScholarClient.search_works", new=AsyncMock(return_value=[])),
        patch("app.integrations.llm_provider.LLMProvider.is_available", return_value=True),
        patch("app.integrations.llm_provider.LLMProvider.generate_json", new=AsyncMock(return_value=mock_gap)),
    ):
        gap_resp = client.post(
            "/api/v1/research/gaps",
            headers=headers,
            json={"topic": "graph neural networks molecules"},
        )
        assert gap_resp.status_code == 200
        g = gap_resp.json()
        assert "should not be treated as proof" in g["disclaimer"].lower()
        assert len(g["potential_gaps"]) == 1
        assert len(g["potential_gaps"][0]["supporting_papers"]) == 1

