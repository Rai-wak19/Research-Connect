from typing import Dict, List, Tuple
from uuid import UUID
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity as sk_cosine
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.database.models.paper import (
    DismissedRecommendation,
    Paper,
    PaperEmbedding,
    PaperView,
    SavedPaper,
)
from app.database.models.project import ProjectMember, ResearchProject
from app.database.models.user import Profile, ResearchInterest
from app.integrations.embedding_provider import EmbeddingUnavailableError, get_embedding_provider
from app.schemas.paper import RecommendationOut
from app.services.embeddings.service import cosine_similarity, ensure_paper_embeddings
from app.services.papers.paper_service import get_saved_paper_ids, paper_to_out
from app.services.search.search_service import search_academic_papers


async def get_paper_recommendations(
    db: Session,
    profile: Profile,
    limit: int = 10,
) -> List[RecommendationOut]:
    interests = list(
        db.scalars(
            select(ResearchInterest.topic).where(ResearchInterest.profile_id == profile.id)
        ).all()
    )
    specializations = list(profile.areas_of_specialization or [])
    project_topics = list(
        db.scalars(
            select(ResearchProject.research_topic)
            .join(ProjectMember, ProjectMember.project_id == ResearchProject.id)
            .where(ProjectMember.user_id == profile.id)
        ).all()
    )

    saved_ids = get_saved_paper_ids(db, profile.id)
    viewed_ids = set(
        db.scalars(
            select(PaperView.paper_id)
            .where(PaperView.user_id == profile.id)
            .order_by(desc(PaperView.viewed_at))
            .limit(15)
        ).all()
    )
    dismissed_ids = set(
        db.scalars(
            select(DismissedRecommendation.paper_id).where(
                DismissedRecommendation.user_id == profile.id
            )
        ).all()
    )

    seed_terms = interests + specializations + project_topics
    # Pull metadata from OpenAlex if local paper pool is sparse and user has interests
    local_count = len(db.scalars(select(Paper.id).limit(20)).all())
    if local_count < 12 and seed_terms:
        await search_academic_papers(
            db=db,
            query=" ".join(seed_terms[:3]),
            user_id=profile.id,
            source="openalex",
            limit=12,
            semantic=False,
        )

    candidates = list(
        db.scalars(
            select(Paper)
            .options(selectinload(Paper.authors))
            .order_by(desc(Paper.citation_count))
            .limit(80)
        ).all()
    )
    # Exclude already saved or dismissed papers from recommendations
    pool = [p for p in candidates if p.id not in saved_ids and p.id not in dismissed_ids]
    if not pool:
        return []

    # Build user query profile text from interests, specializations, projects, and saved/viewed papers
    anchor_papers = []
    if saved_ids or viewed_ids:
        anchor_ids = list(saved_ids | viewed_ids)[:10]
        anchor_papers = list(
            db.scalars(select(Paper).where(Paper.id.in_(anchor_ids))).all()
        )
    anchor_text = " ".join(f"{ap.title} {ap.abstract or ''}" for ap in anchor_papers)
    profile_query = " ".join(seed_terms) + " " + anchor_text
    profile_query = profile_query.strip()

    if not profile_query:
        return []

    scored: List[Tuple[Paper, float, str, str]] = []
    emb_provider = get_embedding_provider()

    if emb_provider.is_available():
        try:
            user_vec = await emb_provider.embed_text(profile_query)
            await ensure_paper_embeddings(db, pool[:30], emb_provider)
            emb_rows = db.scalars(
                select(PaperEmbedding).where(PaperEmbedding.paper_id.in_([p.id for p in pool]))
            ).all()
            emb_map = {r.paper_id: r.embedding for r in emb_rows if r.embedding}
            for p in pool:
                if p.id in emb_map:
                    sim = cosine_similarity(user_vec, emb_map[p.id])
                    if sim > 0.15:
                        reason = _build_reason(p, interests, specializations, project_topics, anchor_papers)
                        scored.append((p, round(sim, 4), reason, "semantic"))
        except EmbeddingUnavailableError:
            scored = []

    if not scored:
        # Scikit-learn TF-IDF similarity over real metadata & abstracts
        docs = [
            f"{p.title} {p.abstract or ''} {' '.join(p.fields_of_study or [])}"
            for p in pool
        ]
        try:
            vectorizer = TfidfVectorizer(stop_words="english")
            matrix = vectorizer.fit_transform([profile_query] + docs)
            sims = sk_cosine(matrix[0:1], matrix[1:]).flatten()
            for p, sim in zip(pool, sims):
                if float(sim) > 0.03:
                    reason = _build_reason(p, interests, specializations, project_topics, anchor_papers)
                    scored.append((p, round(float(sim), 4), reason, "interest_overlap"))
        except ValueError:
            pass

    scored.sort(key=lambda item: item[1], reverse=True)
    return [
        RecommendationOut(
            paper=paper_to_out(p, saved_ids=saved_ids, similarity_score=score),
            score=score,
            reason=reason,
            signal_type=signal,
        )
        for p, score, reason, signal in scored[:limit]
    ]


def _build_reason(
    paper: Paper,
    interests: List[str],
    specializations: List[str],
    project_topics: List[str],
    anchor_papers: List[Paper],
) -> str:
    text = f"{paper.title} {paper.abstract or ''} {' '.join(paper.fields_of_study or [])}".lower()
    for term in interests + specializations:
        if term.lower() in text:
            return f"Recommended because this paper discusses topics related to your interest in {term}."
    for pt in project_topics:
        if any(tok in text for tok in pt.lower().split() if len(tok) > 3):
            return f"Recommended because it aligns with your active research project topic '{pt}'."
    if anchor_papers:
        return f"Recommended based on thematic similarity to papers you recently saved or viewed."
    return "Recommended based on your academic profile and research fields."


def dismiss_recommendation(db: Session, user_id: UUID, paper_id: UUID) -> None:
    existing = db.scalar(
        select(DismissedRecommendation).where(
            DismissedRecommendation.user_id == user_id,
            DismissedRecommendation.paper_id == paper_id,
        )
    )
    if existing is None:
        db.add(DismissedRecommendation(user_id=user_id, paper_id=paper_id))
        db.commit()

