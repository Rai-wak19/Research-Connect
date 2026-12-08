from typing import Any, Dict, List, Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database.models.paper import Paper
from app.database.models.project import ProposalDraft
from app.integrations.llm_provider import LLMProvider, LLMUnavailableError, get_llm_provider
from app.schemas.research import ProposalDraftOut, ProposalDraftUpdate, ProposalGenerateRequest
from app.services.notifications.service import log_activity
from app.services.search.search_service import search_academic_papers

PROPOSAL_SYSTEM_PROMPT = """You are an academic research proposal structuring assistant.
Help the researcher organize a structured research proposal draft from their inputs and the provided retrieved papers.
CRITICAL RULES:
- Clearly mark this as an academic draft requiring human verification.
- Cite ONLY papers from the provided retrieved literature list in preliminary_references. Never invent references or DOIs.
Return valid JSON:
{
  "proposed_title": string,
  "background": string,
  "problem_statement": string,
  "objectives_section": string,
  "research_questions": [string],
  "methodology_section": string,
  "expected_contributions": string,
  "referenced_paper_indices": [integer]
}"""


def proposal_to_out(draft: ProposalDraft) -> ProposalDraftOut:
    return ProposalDraftOut(
        id=draft.id,
        project_id=draft.project_id,
        research_topic=draft.research_topic,
        research_problem=draft.research_problem,
        research_objectives=draft.research_objectives,
        research_field=draft.research_field,
        preferred_methodology=draft.preferred_methodology,
        proposed_title=draft.proposed_title,
        background=draft.background,
        problem_statement=draft.problem_statement,
        objectives_section=draft.objectives_section,
        research_questions=draft.research_questions or [],
        methodology_section=draft.methodology_section,
        expected_contributions=draft.expected_contributions,
        preliminary_references=draft.preliminary_references or [],
        provider_used=draft.provider_used,
        model_used=draft.model_used,
        is_ai_generated=draft.is_ai_generated,
        created_at=draft.created_at,
        updated_at=draft.updated_at,
    )


async def generate_proposal_draft(
    db: Session,
    user_id: UUID,
    req: ProposalGenerateRequest,
    llm: Optional[LLMProvider] = None,
) -> ProposalDraftOut:
    provider = llm or get_llm_provider()
    if not provider.is_available():
        raise LLMUnavailableError(
            "AI Proposal Assistant requires a configured LLM provider (LLM_PROVIDER and LLM_API_KEY). "
            "You can still create and edit manual proposal drafts."
        )

    papers: List[Paper] = []
    if req.paper_ids:
        papers = list(
            db.scalars(
                select(Paper).options(selectinload(Paper.authors)).where(Paper.id.in_(req.paper_ids))
            ).all()
        )
    if len(papers) < 6:
        search_res = await search_academic_papers(
            db=db, query=req.research_topic, user_id=user_id, limit=6, semantic=False
        )
        ids = [p.id for p in search_res.results]
        if ids:
            extra = list(
                db.scalars(
                    select(Paper).options(selectinload(Paper.authors)).where(Paper.id.in_(ids))
                ).all()
            )
            seen = {p.id for p in papers}
            for p in extra:
                if p.id not in seen:
                    papers.append(p)
                    seen.add(p.id)

    ref_pool: List[Dict[str, Any]] = []
    lit_lines: List[str] = []
    for idx, p in enumerate(papers[:8]):
        authors = ", ".join(a.author_name for a in p.authors[:3]) or "Unknown"
        ref_pool.append(
            {
                "paper_id": str(p.id),
                "title": p.title,
                "authors": authors,
                "year": p.publication_year,
                "venue": p.venue,
                "doi": p.doi,
                "source_url": p.source_url,
            }
        )
        lit_lines.append(
            f"[{idx}] {p.title} ({p.publication_year or 'n.d.'}) by {authors}. "
            f"Abstract: {(p.abstract or 'N/A')[:500]}"
        )

    user_prompt = (
        f"Topic: {req.research_topic}\n"
        f"Field: {req.research_field}\n"
        f"Problem: {req.research_problem}\n"
        f"Objectives: {req.research_objectives}\n"
        f"Preferred Methodology: {req.preferred_methodology or 'Not specified'}\n\n"
        "Retrieved Literature for Grounding:\n"
        + ("\n\n".join(lit_lines) if lit_lines else "No external papers retrieved.")
    )

    data, provider_used, model_used = await provider.generate_json(
        system_prompt=PROPOSAL_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=0.2,
        max_tokens=2200,
    )

    ref_indices = [
        i for i in (data.get("referenced_paper_indices") or [])
        if isinstance(i, int) and 0 <= i < len(ref_pool)
    ]
    selected_refs = [ref_pool[i] for i in ref_indices] if ref_indices else ref_pool[:4]

    draft = ProposalDraft(
        user_id=user_id,
        project_id=req.project_id,
        research_topic=req.research_topic,
        research_problem=req.research_problem,
        research_objectives=req.research_objectives,
        research_field=req.research_field,
        preferred_methodology=req.preferred_methodology,
        proposed_title=str(data.get("proposed_title") or req.research_topic),
        background=str(data.get("background") or ""),
        problem_statement=str(data.get("problem_statement") or req.research_problem),
        objectives_section=str(data.get("objectives_section") or req.research_objectives),
        research_questions=[str(q) for q in (data.get("research_questions") or [])],
        methodology_section=str(data.get("methodology_section") or ""),
        expected_contributions=str(data.get("expected_contributions") or ""),
        preliminary_references=selected_refs,
        provider_used=provider_used,
        model_used=model_used,
        is_ai_generated=True,
    )
    db.add(draft)
    log_activity(
        db,
        user_id=user_id,
        project_id=req.project_id,
        action="created_proposal_draft",
        entity_type="proposal",
        entity_id=str(draft.id),
        summary=f"Generated proposal draft: {draft.proposed_title[:100]}",
    )
    db.commit()
    db.refresh(draft)
    return proposal_to_out(draft)


def create_manual_proposal_draft(
    db: Session,
    user_id: UUID,
    req: ProposalGenerateRequest,
) -> ProposalDraftOut:
    draft = ProposalDraft(
        user_id=user_id,
        project_id=req.project_id,
        research_topic=req.research_topic,
        research_problem=req.research_problem,
        research_objectives=req.research_objectives,
        research_field=req.research_field,
        preferred_methodology=req.preferred_methodology,
        proposed_title=req.research_topic,
        background="",
        problem_statement=req.research_problem,
        objectives_section=req.research_objectives,
        research_questions=[],
        methodology_section=req.preferred_methodology or "",
        expected_contributions="",
        preliminary_references=[],
        provider_used="manual",
        model_used="none",
        is_ai_generated=False,
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return proposal_to_out(draft)


def update_proposal_draft(
    db: Session,
    user_id: UUID,
    draft_id: UUID,
    data: ProposalDraftUpdate,
) -> ProposalDraftOut:
    draft = db.get(ProposalDraft, draft_id)
    if draft is None or draft.user_id != user_id:
        raise PermissionError("Proposal draft not found or access denied.")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(draft, field, value)
    db.commit()
    db.refresh(draft)
    return proposal_to_out(draft)

