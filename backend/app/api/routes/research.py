from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.rate_limit import limiter
from app.database.models.document import ResearchQuestion
from app.database.models.project import ProposalDraft
from app.database.models.user import Profile
from app.database.session import get_db
from app.integrations.llm_provider import LLMRequestError, LLMUnavailableError
from app.schemas.common import MessageResponse
from app.schemas.paper import RecommendationOut
from app.schemas.research import (
    KnowledgeGraphOut,
    ProposalDraftOut,
    ProposalDraftUpdate,
    ProposalGenerateRequest,
    ResearchGapRequest,
    ResearchGapRunOut,
)
from app.services.analysis.gap_discovery import SCIENTIFIC_DISCLAIMER, discover_research_gaps
from app.services.analysis.proposal_assistant import (
    create_manual_proposal_draft,
    generate_proposal_draft,
    proposal_to_out,
    update_proposal_draft,
)
from app.services.knowledge_graph.service import build_research_knowledge_graph
from app.services.recommendations.service import dismiss_recommendation, get_paper_recommendations

router = APIRouter(prefix="/research", tags=["research-intelligence"])


@router.get("/recommendations", response_model=List[RecommendationOut])
async def get_recommendations(
    limit: int = Query(default=10, ge=1, le=25),
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return await get_paper_recommendations(db, current_user, limit=limit)


@router.post("/recommendations/{paper_id}/dismiss", response_model=MessageResponse)
def dismiss_rec(
    paper_id: UUID,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dismiss_recommendation(db, current_user.id, paper_id)
    return MessageResponse(message="Recommendation dismissed")


@router.post("/gaps", response_model=ResearchGapRunOut)
@limiter.limit("12/minute")
async def run_gap_discovery(
    request: Request,
    payload: ResearchGapRequest,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return await discover_research_gaps(
            db=db,
            user_id=current_user.id,
            topic=payload.topic,
            paper_ids=payload.paper_ids,
            max_papers=payload.max_papers,
        )
    except LLMUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except LLMRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/gaps/history", response_model=List[ResearchGapRunOut])
def get_gap_history(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(ResearchQuestion)
        .where(ResearchQuestion.user_id == current_user.id)
        .order_by(desc(ResearchQuestion.created_at))
        .limit(15)
    ).all()
    out: List[ResearchGapRunOut] = []
    for r in rows:
        p = r.analysis_payload or {}
        out.append(
            ResearchGapRunOut(
                id=r.id,
                topic=r.topic,
                disclaimer=p.get("disclaimer", SCIENTIFIC_DISCLAIMER),
                papers_analyzed_count=int(p.get("papers_analyzed_count") or 0),
                recurring_themes=p.get("recurring_themes") or [],
                common_methodologies=p.get("common_methodologies") or [],
                frequently_studied_problems=p.get("frequently_studied_problems") or [],
                stated_limitations=p.get("stated_limitations") or [],
                potential_gaps=p.get("potential_gaps") or [],
                recommended_papers=p.get("recommended_papers") or [],
                provider_used=r.provider_used,
                model_used=r.model_used,
                created_at=r.created_at,
            )
        )
    return out


@router.get("/knowledge-graph", response_model=KnowledgeGraphOut)
def get_knowledge_graph(
    topic: Optional[str] = Query(default=None, max_length=200),
    project_id: Optional[UUID] = Query(default=None),
    limit: int = Query(default=25, ge=5, le=50),
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return build_research_knowledge_graph(
        db=db,
        user_id=current_user.id,
        topic_filter=topic,
        project_id=project_id,
        limit=limit,
    )


@router.get("/proposals", response_model=List[ProposalDraftOut])
def list_proposals(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(ProposalDraft)
        .where(ProposalDraft.user_id == current_user.id)
        .order_by(desc(ProposalDraft.updated_at))
    ).all()
    return [proposal_to_out(d) for d in rows]


@router.post("/proposals/generate", response_model=ProposalDraftOut)
@limiter.limit("12/minute")
async def generate_proposal(
    request: Request,
    payload: ProposalGenerateRequest,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return await generate_proposal_draft(db, current_user.id, payload)
    except LLMUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except LLMRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.post("/proposals/manual", response_model=ProposalDraftOut)
def create_manual_proposal(
    payload: ProposalGenerateRequest,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_manual_proposal_draft(db, current_user.id, payload)


@router.put("/proposals/{draft_id}", response_model=ProposalDraftOut)
def edit_proposal(
    draft_id: UUID,
    payload: ProposalDraftUpdate,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return update_proposal_draft(db, current_user.id, draft_id, payload)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.delete("/proposals/{draft_id}", response_model=MessageResponse)
def delete_proposal(
    draft_id: UUID,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    draft = db.get(ProposalDraft, draft_id)
    if draft is None or draft.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Proposal draft not found")
    db.delete(draft)
    db.commit()
    return MessageResponse(message="Proposal draft deleted")

