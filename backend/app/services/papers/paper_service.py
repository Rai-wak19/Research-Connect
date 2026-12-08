from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional, Set
from uuid import UUID
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.database.models.paper import (
    CollectionPaper,
    Paper,
    PaperAuthor,
    PaperCollection,
    PaperView,
    SavedPaper,
)
from app.schemas.paper import CollectionCreate, CollectionOut, PaperAuthorOut, PaperOut
from app.services.notifications.service import log_activity


def paper_to_out(
    paper: Paper,
    saved_ids: Optional[Set[UUID]] = None,
    similarity_score: Optional[float] = None,
) -> PaperOut:
    return PaperOut(
        id=paper.id,
        external_id=paper.external_id,
        source=paper.source,
        doi=paper.doi,
        title=paper.title,
        abstract=paper.abstract,
        publication_year=paper.publication_year,
        publication_date=paper.publication_date,
        venue=paper.venue,
        publication_type=paper.publication_type,
        fields_of_study=paper.fields_of_study or [],
        citation_count=paper.citation_count,
        is_open_access=paper.is_open_access,
        open_access_url=paper.open_access_url,
        source_url=paper.source_url,
        referenced_dois=paper.referenced_dois or [],
        authors=[PaperAuthorOut.model_validate(a) for a in paper.authors],
        is_saved=(paper.id in saved_ids) if saved_ids is not None else False,
        similarity_score=similarity_score,
    )


def get_saved_paper_ids(db: Session, user_id: UUID) -> Set[UUID]:
    rows = db.scalars(select(SavedPaper.paper_id).where(SavedPaper.user_id == user_id)).all()
    return set(rows)


def upsert_papers_from_metadata(db: Session, items: Iterable[Dict[str, Any]]) -> List[Paper]:
    persisted: List[Paper] = []
    for item in items:
        source = item["source"]
        ext_id = item["external_id"]
        doi = item.get("doi")

        existing = db.scalar(
            select(Paper)
            .options(selectinload(Paper.authors))
            .where(Paper.source == source, Paper.external_id == ext_id)
        )
        if existing is None and doi:
            existing = db.scalar(
                select(Paper).options(selectinload(Paper.authors)).where(Paper.doi == doi)
            )

        if existing is not None:
            # Enrich missing abstract / OA url / citation count without overwriting richer data
            if not existing.abstract and item.get("abstract"):
                existing.abstract = item["abstract"]
            if not existing.open_access_url and item.get("open_access_url"):
                existing.open_access_url = item["open_access_url"]
                existing.is_open_access = bool(item.get("is_open_access"))
            if (item.get("citation_count") or 0) > existing.citation_count:
                existing.citation_count = int(item["citation_count"])
            if not existing.referenced_dois and item.get("referenced_dois"):
                existing.referenced_dois = item["referenced_dois"]
            persisted.append(existing)
            continue

        paper = Paper(
            external_id=ext_id,
            source=source,
            doi=doi,
            title=item["title"],
            abstract=item.get("abstract"),
            publication_year=item.get("publication_year"),
            publication_date=item.get("publication_date"),
            venue=item.get("venue"),
            publication_type=item.get("publication_type"),
            fields_of_study=item.get("fields_of_study") or [],
            citation_count=int(item.get("citation_count") or 0),
            is_open_access=bool(item.get("is_open_access")),
            open_access_url=item.get("open_access_url"),
            source_url=item.get("source_url"),
            referenced_dois=item.get("referenced_dois") or [],
            raw_metadata=item.get("raw_metadata") or {},
        )
        db.add(paper)
        db.flush()

        for au in item.get("authors") or []:
            db.add(
                PaperAuthor(
                    paper_id=paper.id,
                    author_name=au["author_name"][:300],
                    external_author_id=au.get("external_author_id"),
                    orcid=au.get("orcid"),
                    institution=au.get("institution"),
                    position=int(au.get("position") or 0),
                )
            )
        db.flush()
        db.refresh(paper)
        persisted.append(paper)

    db.commit()
    return persisted


def save_paper_for_user(db: Session, user_id: UUID, paper_id: UUID) -> bool:
    existing = db.scalar(
        select(SavedPaper).where(SavedPaper.user_id == user_id, SavedPaper.paper_id == paper_id)
    )
    if existing is None:
        db.add(SavedPaper(user_id=user_id, paper_id=paper_id))
        paper = db.get(Paper, paper_id)
        log_activity(
            db,
            user_id=user_id,
            action="saved_paper",
            entity_type="paper",
            entity_id=str(paper_id),
            summary=f"Saved paper: {paper.title[:120] if paper else str(paper_id)}",
        )
        db.commit()
        return True
    return False


def unsave_paper_for_user(db: Session, user_id: UUID, paper_id: UUID) -> bool:
    existing = db.scalar(
        select(SavedPaper).where(SavedPaper.user_id == user_id, SavedPaper.paper_id == paper_id)
    )
    if existing is not None:
        db.delete(existing)
        db.commit()
        return True
    return False


def record_paper_view(db: Session, user_id: UUID, paper_id: UUID) -> None:
    existing = db.scalar(
        select(PaperView).where(PaperView.user_id == user_id, PaperView.paper_id == paper_id)
    )
    now = datetime.now(timezone.utc)
    if existing is not None:
        existing.viewed_at = now
    else:
        db.add(PaperView(user_id=user_id, paper_id=paper_id, viewed_at=now))
    db.commit()


def list_saved_papers(db: Session, user_id: UUID) -> List[PaperOut]:
    rows = db.scalars(
        select(SavedPaper)
        .options(selectinload(SavedPaper.paper).selectinload(Paper.authors))
        .where(SavedPaper.user_id == user_id)
        .order_by(desc(SavedPaper.saved_at))
    ).all()
    saved_ids = {r.paper_id for r in rows}
    return [paper_to_out(r.paper, saved_ids=saved_ids) for r in rows if r.paper is not None]


def list_collections(db: Session, user_id: UUID) -> List[CollectionOut]:
    saved_ids = get_saved_paper_ids(db, user_id)
    cols = db.scalars(
        select(PaperCollection)
        .options(
            selectinload(PaperCollection.items)
            .selectinload(CollectionPaper.paper)
            .selectinload(Paper.authors)
        )
        .where(PaperCollection.user_id == user_id)
        .order_by(desc(PaperCollection.updated_at))
    ).all()
    out: List[CollectionOut] = []
    for col in cols:
        papers = [paper_to_out(it.paper, saved_ids=saved_ids) for it in col.items if it.paper]
        out.append(
            CollectionOut(
                id=col.id,
                name=col.name,
                description=col.description,
                color=col.color,
                paper_count=len(papers),
                papers=papers,
                created_at=col.created_at,
                updated_at=col.updated_at,
            )
        )
    return out


def create_collection(db: Session, user_id: UUID, data: CollectionCreate) -> CollectionOut:
    col = PaperCollection(
        user_id=user_id,
        name=data.name.strip(),
        description=data.description.strip() if data.description else None,
        color=data.color,
    )
    db.add(col)
    db.commit()
    db.refresh(col)
    return CollectionOut(
        id=col.id,
        name=col.name,
        description=col.description,
        color=col.color,
        paper_count=0,
        papers=[],
        created_at=col.created_at,
        updated_at=col.updated_at,
    )


def add_paper_to_collection(db: Session, user_id: UUID, collection_id: UUID, paper_id: UUID) -> bool:
    col = db.get(PaperCollection, collection_id)
    if col is None or col.user_id != user_id:
        return False
    existing = db.scalar(
        select(CollectionPaper).where(
            CollectionPaper.collection_id == collection_id,
            CollectionPaper.paper_id == paper_id,
        )
    )
    if existing is None:
        db.add(CollectionPaper(collection_id=collection_id, paper_id=paper_id))
        db.commit()
    return True


def remove_paper_from_collection(db: Session, user_id: UUID, collection_id: UUID, paper_id: UUID) -> bool:
    col = db.get(PaperCollection, collection_id)
    if col is None or col.user_id != user_id:
        return False
    existing = db.scalar(
        select(CollectionPaper).where(
            CollectionPaper.collection_id == collection_id,
            CollectionPaper.paper_id == paper_id,
        )
    )
    if existing is not None:
        db.delete(existing)
        db.commit()
    return True

