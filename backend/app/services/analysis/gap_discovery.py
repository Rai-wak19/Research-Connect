from typing import Any, Dict, List, Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database.models.document import ResearchQuestion
from app.database.models.paper import Paper
from app.integrations.llm_provider import LLMProvider, LLMUnavailableError, get_llm_provider
from app.schemas.research import GapDirectionOut, ResearchGapRunOut
from app.services.notifications.service import log_activity
from app.services.search.search_service import search_academic_papers

GAP_SYSTEM_PROMPT = """You are an academic literature synthesis assistant.
Analyze the provided set of retrieved academic papers (titles, years, venues, abstracts, fields).
CRITICAL SCIENTIFIC REQUIREMENTS:
- A limited literature sample CANNOT prove that nobody has studied a topic globally.
- Label all findings as "potential research gaps or underexplored directions within the retrieved literature sample".
- Cite ONLY the provided paper titles/IDs as supporting evidence. Never invent papers or citations.
Return valid JSON with exact structure:
{
  "recurring_themes": [string],
  "common_methodologies": [string],
  "frequently_studied_problems": [string],
  "stated_limitations": [string],
  "potential_gaps": [
    {
      "direction": string,
      "explanation": string,
      "supporting_paper_indices": [integer],
      "evidence_from_literature": string,
      "relevant_limitations": [string],
      "suggested_research_question": string,
      "potential_methodology": string,
      "evidence_strength": "exploratory" | "moderate" | "strong_in_retrieved_set"
    }
  ],
  "recommended_paper_indices": [integer]
}"""

SCIENTIFIC_DISCLAIMER = (
    "These directions represent potential underexplored areas within the retrieved sample of "
    "papers and should not be treated as proof of an absolute gap across all literature. "
    "Independently verify supporting papers before finalizing a research topic."
)


async def discover_research_gaps(
    db: Session,
    user_id: UUID,
    topic: str,
    paper_ids: Optional[List[UUID]] = None,
    max_papers: int = 12,
    llm: Optional[LLMProvider] = None,
) -> ResearchGapRunOut:
    provider = llm or get_llm_provider()
    if not provider.is_available():
        raise LLMUnavailableError(
            "Research Gap Discovery requires a configured LLM provider (LLM_PROVIDER and LLM_API_KEY). "
            "You can still search and collect papers in your library."
        )

    papers: List[Paper] = []
    if paper_ids:
        papers = list(
            db.scalars(
                select(Paper).options(selectinload(Paper.authors)).where(Paper.id.in_(paper_ids))
            ).all()
        )

    if len(papers) < max_papers:
        search_res = await search_academic_papers(
            db=db,
            query=topic,
            user_id=user_id,
            limit=max_papers,
            semantic=False,
        )
        fetched_ids = [p.id for p in search_res.results]
        if fetched_ids:
            extra = list(
                db.scalars(
                    select(Paper).options(selectinload(Paper.authors)).where(Paper.id.in_(fetched_ids))
                ).all()
            )
            seen = {p.id for p in papers}
            for p in extra:
                if p.id not in seen and len(papers) < max_papers:
                    papers.append(p)
                    seen.add(p.id)

    if not papers:
        raise ValueError("No relevant academic papers could be retrieved for this topic.")

    corpus_lines: List[str] = []
    paper_summaries: List[Dict[str, Any]] = []
    for idx, p in enumerate(papers):
        authors = ", ".join(a.author_name for a in p.authors[:4]) or "Unknown"
        abstract = (p.abstract or "Abstract unavailable.")[:1000]
        corpus_lines.append(
            f"[{idx}] Title: {p.title}\n"
            f"Authors: {authors} | Year: {p.publication_year or 'n.d.'} | Citations: {p.citation_count}\n"
            f"Fields: {', '.join(p.fields_of_study or [])}\n"
            f"Abstract: {abstract}"
        )
        paper_summaries.append(
            {
                "id": str(p.id),
                "title": p.title,
                "year": p.publication_year,
                "doi": p.doi,
                "source_url": p.source_url,
                "authors": [a.author_name for a in p.authors[:3]],
            }
        )

    user_prompt = (
        f"Research Topic: {topic}\n"
        f"Retrieved Literature Sample ({len(papers)} papers):\n\n"
        + "\n\n".join(corpus_lines)
    )

    data, provider_used, model_used = await provider.generate_json(
        system_prompt=GAP_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=0.2,
        max_tokens=2400,
    )

    gaps: List[GapDirectionOut] = []
    for raw_gap in data.get("potential_gaps") or []:
        indices = [
            i for i in (raw_gap.get("supporting_paper_indices") or [])
            if isinstance(i, int) and 0 <= i < len(paper_summaries)
        ]
        supporting = [paper_summaries[i] for i in indices]
        strength = str(raw_gap.get("evidence_strength") or "exploratory")
        if strength not in {"exploratory", "moderate", "strong_in_retrieved_set"}:
            strength = "exploratory"
        gaps.append(
            GapDirectionOut(
                direction=str(raw_gap.get("direction") or "Underexplored direction"),
                explanation=str(raw_gap.get("explanation") or ""),
                supporting_papers=supporting,
                evidence_from_literature=str(raw_gap.get("evidence_from_literature") or ""),
                relevant_limitations=[str(x) for x in (raw_gap.get("relevant_limitations") or [])],
                suggested_research_question=str(raw_gap.get("suggested_research_question") or ""),
                potential_methodology=str(raw_gap.get("potential_methodology") or ""),
                evidence_strength=strength,
            )
        )

    rec_indices = [
        i for i in (data.get("recommended_paper_indices") or [])
        if isinstance(i, int) and 0 <= i < len(paper_summaries)
    ]
    recommended = [paper_summaries[i] for i in rec_indices] or paper_summaries[:3]

    payload = {
        "disclaimer": SCIENTIFIC_DISCLAIMER,
        "papers_analyzed_count": len(papers),
        "recurring_themes": [str(x) for x in (data.get("recurring_themes") or [])],
        "common_methodologies": [str(x) for x in (data.get("common_methodologies") or [])],
        "frequently_studied_problems": [str(x) for x in (data.get("frequently_studied_problems") or [])],
        "stated_limitations": [str(x) for x in (data.get("stated_limitations") or [])],
        "potential_gaps": [g.model_dump() for g in gaps],
        "recommended_papers": recommended,
    }

    record = ResearchQuestion(
        user_id=user_id,
        topic=topic,
        seed_paper_ids=[str(p.id) for p in papers],
        analysis_payload=payload,
        provider_used=provider_used,
        model_used=model_used,
    )
    db.add(record)
    log_activity(
        db,
        user_id=user_id,
        action="discovered_research_gaps",
        entity_type="research_gap",
        entity_id=str(record.id),
        summary=f"Explored potential research gaps for '{topic[:100]}'",
    )
    db.commit()
    db.refresh(record)

    return ResearchGapRunOut(
        id=record.id,
        topic=record.topic,
        disclaimer=SCIENTIFIC_DISCLAIMER,
        papers_analyzed_count=len(papers),
        recurring_themes=payload["recurring_themes"],
        common_methodologies=payload["common_methodologies"],
        frequently_studied_problems=payload["frequently_studied_problems"],
        stated_limitations=payload["stated_limitations"],
        potential_gaps=gaps,
        recommended_papers=recommended,
        provider_used=provider_used,
        model_used=model_used,
        created_at=record.created_at,
    )

