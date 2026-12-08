from typing import List, Literal, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import get_current_user, get_optional_user
from app.database.models.paper import Paper
from app.database.models.user import Profile
from app.database.session import get_db
from app.schemas.common import MessageResponse
from app.schemas.paper import (
    CitationExportOut,
    CollectionCreate,
    CollectionOut,
    PaperCompareRequest,
    PaperOut,
    PaperSearchResponse,
)
from app.services.papers.citation_formatter import format_citation
from app.services.papers.paper_service import (
    add_paper_to_collection,
    create_collection,
    get_saved_paper_ids,
    list_collections,
    list_saved_papers,
    paper_to_out,
    record_paper_view,
    remove_paper_from_collection,
    save_paper_for_user,
    unsave_paper_for_user,
)
from app.services.search.search_service import search_academic_papers

router = APIRouter(prefix="/papers", tags=["papers"])


@router.get("/search", response_model=PaperSearchResponse)
async def search_papers(
    q: str = Query(default="", max_length=400),
    source: str = Query(default="all"),
    year_from: Optional[int] = Query(default=None, ge=1800, le=2100),
    year_to: Optional[int] = Query(default=None, ge=1800, le=2100),
    author: Optional[str] = Query(default=None, max_length=200),
    field: Optional[str] = Query(default=None, max_length=200),
    publication_type: Optional[str] = Query(default=None, max_length=100),
    open_access_only: bool = Query(default=False),
    sort: Literal["relevance", "citations", "newest"] = Query(default="relevance"),
    semantic: bool = Query(default=True),
    page: int = Query(default=1, ge=1, le=50),
    limit: int = Query(default=15, ge=1, le=25),
    current_user: Optional[Profile] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return await search_academic_papers(
        db=db,
        query=q,
        user_id=current_user.id if current_user else None,
        source=source,
        year_from=year_from,
        year_to=year_to,
        author=author,
        field=field,
        publication_type=publication_type,
        open_access_only=open_access_only,
        sort=sort,
        semantic=semantic,
        page=page,
        limit=limit,
    )


@router.get("/saved", response_model=List[PaperOut])
def get_saved_papers(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_saved_papers(db, current_user.id)


@router.get("/collections", response_model=List[CollectionOut])
def get_collections(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_collections(db, current_user.id)


@router.post("/collections", response_model=CollectionOut, status_code=status.HTTP_201_CREATED)
def create_user_collection(
    payload: CollectionCreate,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_collection(db, current_user.id, payload)


@router.post("/collections/{collection_id}/papers/{paper_id}", response_model=MessageResponse)
def add_to_collection(
    collection_id: UUID,
    paper_id: UUID,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not db.get(Paper, paper_id):
        raise HTTPException(status_code=404, detail="Paper not found")
    ok = add_paper_to_collection(db, current_user.id, collection_id, paper_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Collection not found")
    return MessageResponse(message="Paper added to collection")


@router.delete("/collections/{collection_id}/papers/{paper_id}", response_model=MessageResponse)
def remove_from_collection(
    collection_id: UUID,
    paper_id: UUID,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ok = remove_paper_from_collection(db, current_user.id, collection_id, paper_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Collection not found")
    return MessageResponse(message="Paper removed from collection")


@router.post("/compare", response_model=List[PaperOut])
def compare_papers(
    payload: PaperCompareRequest,
    current_user: Optional[Profile] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    papers = list(
        db.scalars(
            select(Paper).options(selectinload(Paper.authors)).where(Paper.id.in_(payload.paper_ids))
        ).all()
    )
    saved_ids = get_saved_paper_ids(db, current_user.id) if current_user else set()
    return [paper_to_out(p, saved_ids=saved_ids) for p in papers]


@router.get("/{paper_id}", response_model=PaperOut)
def get_paper_detail(
    paper_id: UUID,
    current_user: Optional[Profile] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    paper = db.scalar(
        select(Paper).options(selectinload(Paper.authors)).where(Paper.id == paper_id)
    )
    if paper is None:
        raise HTTPException(status_code=404, detail="Paper not found")
    if current_user:
        record_paper_view(db, current_user.id, paper_id)
    saved_ids = get_saved_paper_ids(db, current_user.id) if current_user else set()
    return paper_to_out(paper, saved_ids=saved_ids)


@router.post("/{paper_id}/save", response_model=MessageResponse)
def save_paper(
    paper_id: UUID,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not db.get(Paper, paper_id):
        raise HTTPException(status_code=404, detail="Paper not found")
    save_paper_for_user(db, current_user.id, paper_id)
    return MessageResponse(message="Paper saved to library")


@router.delete("/{paper_id}/save", response_model=MessageResponse)
def unsave_paper(
    paper_id: UUID,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    unsave_paper_for_user(db, current_user.id, paper_id)
    return MessageResponse(message="Paper removed from library")


@router.get("/{paper_id}/citation", response_model=CitationExportOut)
def export_citation(
    paper_id: UUID,
    fmt: Literal["apa", "ieee", "bibtex"] = Query(default="apa"),
    db: Session = Depends(get_db),
):
    paper = db.scalar(
        select(Paper).options(selectinload(Paper.authors)).where(Paper.id == paper_id)
    )
    if paper is None:
        raise HTTPException(status_code=404, detail="Paper not found")
    citation, missing = format_citation(paper, fmt)
    return CitationExportOut(
        paper_id=paper.id,
        format=fmt,
        citation=citation,
        missing_fields=missing,
    )

