import asyncio
import logging
from typing import Dict, List, Optional
from uuid import UUID
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity as sk_cosine
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.database.models.paper import Paper, PaperEmbedding
from app.integrations.crossref import CrossrefClient
from app.integrations.embedding_provider import EmbeddingUnavailableError, get_embedding_provider
from app.integrations.openalex import OpenAlexClient
from app.integrations.semantic_scholar import SemanticScholarClient
from app.schemas.paper import PaperOut, PaperSearchResponse
from app.services.embeddings.service import cosine_similarity, ensure_paper_embeddings
from app.services.papers.paper_service import get_saved_paper_ids, paper_to_out, upsert_papers_from_metadata

logger = logging.getLogger(__name__)


async def search_academic_papers(
    db: Session,
    query: str,
    user_id: Optional[UUID] = None,
    source: str = "all",
    year_from: Optional[int] = None,
    year_to: Optional[int] = None,
    author: Optional[str] = None,
    field: Optional[str] = None,
    publication_type: Optional[str] = None,
    open_access_only: bool = False,
    sort: str = "relevance",
    semantic: bool = True,
    page: int = 1,
    limit: int = 15,
) -> PaperSearchResponse:
    settings = get_settings()
    oa_client = OpenAlexClient(mailto=settings.OPENALEX_MAILTO)
    cr_client = CrossrefClient(mailto=settings.CROSSREF_MAILTO)
    s2_client = SemanticScholarClient(api_key=settings.SEMANTIC_SCHOLAR_API_KEY)

    src = (source or "all").lower()
    sources_queried: List[str] = []
    tasks = []

    if src in {"all", "openalex"}:
        sources_queried.append("openalex")
        tasks.append(
            oa_client.search_works(
                query=query,
                limit=limit,
                page=page,
                year_from=year_from,
                year_to=year_to,
                author=author,
                open_access_only=open_access_only,
                publication_type=publication_type,
                sort=sort,
            )
        )
    if src in {"all", "crossref"}:
        sources_queried.append("crossref")
        tasks.append(
            cr_client.search_works(
                query=query,
                limit=min(limit, 10),
                year_from=year_from,
                year_to=year_to,
                author=author,
                publication_type=publication_type,
            )
        )
    if src in {"all", "semantic_scholar"}:
        sources_queried.append("semantic_scholar")
        tasks.append(
            s2_client.search_works(
                query=query,
                limit=min(limit, 10),
                year_from=year_from,
                year_to=year_to,
                open_access_only=open_access_only,
            )
        )

    fetched_batches = await asyncio.gather(*tasks, return_exceptions=True)
    raw_items: List[Dict] = []
    for batch in fetched_batches:
        if isinstance(batch, Exception):
            logger.warning("Academic source search raised exception: %s", type(batch).__name__)
            continue
        raw_items.extend(batch)

    persisted = upsert_papers_from_metadata(db, raw_items) if raw_items else []

    # Also query local cached papers when external APIs return few or zero results (e.g. offline/rate-limited)
    q_clean = query.strip()
    local_stmt = select(Paper).options(selectinload(Paper.authors))
    if q_clean:
        pattern = f"%{q_clean}%"
        local_stmt = local_stmt.where(
            (Paper.title.ilike(pattern))
            | (Paper.abstract.ilike(pattern))
            | (Paper.doi.ilike(pattern))
        )
    local_papers = list(db.scalars(local_stmt.limit(30)).all())

    # Deduplicate by paper.id and normalized DOI/title
    by_id: Dict[UUID, Paper] = {}
    seen_keys = set()
    for p in persisted + local_papers:
        key = (p.doi or p.title).lower().strip()
        if p.id not in by_id and key not in seen_keys:
            by_id[p.id] = p
            seen_keys.add(key)

    candidates = list(by_id.values())

    # Apply strict local post-filters so Crossref/S2/local results honor all user filters
    filtered: List[Paper] = []
    for p in candidates:
        if year_from and (p.publication_year is None or p.publication_year < year_from):
            continue
        if year_to and (p.publication_year is None or p.publication_year > year_to):
            continue
        if open_access_only and not p.is_open_access:
            continue
        if src != "all" and p.source != src:
            continue
        if author:
            au_lower = author.strip().lower()
            if not any(au_lower in a.author_name.lower() for a in p.authors):
                continue
        if field:
            f_lower = field.strip().lower()
            fields_joined = " ".join(p.fields_of_study or []).lower()
            if f_lower not in fields_joined and f_lower not in (p.title + " " + (p.abstract or "")).lower():
                continue
        if publication_type:
            if not p.publication_type or publication_type.lower() not in p.publication_type.lower():
                continue
        filtered.append(p)

    # Semantic ranking when requested and embedding provider is configured
    emb_provider = get_embedding_provider()
    semantic_available = False
    search_mode = "keyword_fallback"
    notice: Optional[str] = None
    scores: Dict[UUID, float] = {}

    if semantic and q_clean and filtered:
        if emb_provider.is_available():
            try:
                query_vec = await emb_provider.embed_text(q_clean)
                indexed = await ensure_paper_embeddings(db, filtered, emb_provider)
                if indexed:
                    emb_rows = db.scalars(
                        select(PaperEmbedding).where(
                            PaperEmbedding.paper_id.in_([p.id for p in filtered])
                        )
                    ).all()
                    emb_map = {row.paper_id: row.embedding for row in emb_rows if row.embedding}
                    for p in filtered:
                        if p.id in emb_map:
                            scores[p.id] = round(cosine_similarity(query_vec, emb_map[p.id]), 4)
                    semantic_available = True
                    search_mode = "hybrid_semantic"
            except EmbeddingUnavailableError:
                semantic_available = False
        if not semantic_available:
            notice = (
                "Semantic embedding provider is not configured or unavailable; "
                "using keyword and TF-IDF relevance ranking."
            )
            # Local scikit-learn TF-IDF fallback for genuine lexical relevance ranking
            docs = [f"{p.title} {p.abstract or ''} {' '.join(p.fields_of_study or [])}" for p in filtered]
            try:
                vectorizer = TfidfVectorizer(stop_words="english")
                matrix = vectorizer.fit_transform([q_clean] + docs)
                sims = sk_cosine(matrix[0:1], matrix[1:]).flatten()
                for p, sim in zip(filtered, sims):
                    scores[p.id] = round(float(sim), 4)
            except ValueError:
                pass
    elif not q_clean:
        search_mode = "metadata_filter"

    if sort == "citations":
        filtered.sort(key=lambda p: (p.citation_count, scores.get(p.id, 0.0)), reverse=True)
    elif sort == "newest":
        filtered.sort(key=lambda p: (p.publication_year or 0, scores.get(p.id, 0.0)), reverse=True)
    else:
        filtered.sort(key=lambda p: (scores.get(p.id, 0.0), p.citation_count), reverse=True)

    saved_ids = get_saved_paper_ids(db, user_id) if user_id else set()
    page_items = filtered[:limit]
    results: List[PaperOut] = [
        paper_to_out(p, saved_ids=saved_ids, similarity_score=scores.get(p.id))
        for p in page_items
    ]

    return PaperSearchResponse(
        query=query,
        search_mode=search_mode,
        semantic_available=semantic_available,
        notice=notice,
        total=len(filtered),
        page=page,
        limit=limit,
        sources_queried=sources_queried,
        results=results,
    )

