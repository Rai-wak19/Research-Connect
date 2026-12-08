import logging
from typing import List, Optional, Sequence
import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models.document import DocumentChunk
from app.database.models.paper import Paper, PaperEmbedding
from app.integrations.embedding_provider import EmbeddingProvider, EmbeddingUnavailableError, get_embedding_provider

logger = logging.getLogger(__name__)


def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    va = np.array(a, dtype=np.float32)
    vb = np.array(b, dtype=np.float32)
    na = float(np.linalg.norm(va))
    nb = float(np.linalg.norm(vb))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return float(np.dot(va, vb) / (na * nb))


async def ensure_paper_embeddings(
    db: Session,
    papers: List[Paper],
    provider: Optional[EmbeddingProvider] = None,
) -> bool:
    """
    Generate embeddings only for papers that do not already have a PaperEmbedding row.
    Returns True if embeddings are available, False if embedding service is unavailable.
    """
    emb_provider = provider or get_embedding_provider()
    if not emb_provider.is_available() or not papers:
        return False

    paper_ids = [p.id for p in papers]
    existing_ids = set(
        db.scalars(select(PaperEmbedding.paper_id).where(PaperEmbedding.paper_id.in_(paper_ids))).all()
    )
    missing = [p for p in papers if p.id not in existing_ids]
    if not missing:
        return True

    texts = [
        f"{p.title}. {(p.abstract or '')[:1500]} {' '.join(p.fields_of_study or [])}".strip()
        for p in missing
    ]
    try:
        vectors = await emb_provider.embed_texts(texts)
    except EmbeddingUnavailableError as exc:
        logger.info("Embedding unavailable during paper indexing: %s", exc)
        return False

    for paper, vec in zip(missing, vectors):
        db.add(
            PaperEmbedding(
                paper_id=paper.id,
                model_name=emb_provider.model_name,
                embedding=vec,
            )
        )
    db.commit()
    return True


async def ensure_chunk_embeddings(
    db: Session,
    chunks: List[DocumentChunk],
    provider: Optional[EmbeddingProvider] = None,
) -> bool:
    emb_provider = provider or get_embedding_provider()
    if not emb_provider.is_available() or not chunks:
        return False

    missing = [c for c in chunks if not c.embedding]
    if not missing:
        return True

    texts = [c.content for c in missing]
    try:
        # Process in batches of 20 to avoid payload limits on hosted endpoints
        for i in range(0, len(missing), 20):
            batch_chunks = missing[i : i + 20]
            batch_texts = texts[i : i + 20]
            vectors = await emb_provider.embed_texts(batch_texts)
            for chunk, vec in zip(batch_chunks, vectors):
                chunk.embedding = vec
        db.commit()
        return True
    except EmbeddingUnavailableError as exc:
        logger.info("Embedding unavailable during document chunking: %s", exc)
        return False

