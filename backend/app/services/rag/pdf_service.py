import logging
import re
from dataclasses import dataclass
from typing import List, Optional, Tuple
from uuid import UUID

import pymupdf
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity as sk_cosine
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.models.document import DocumentChunk, UploadedDocument
from app.integrations.embedding_provider import EmbeddingUnavailableError, get_embedding_provider
from app.integrations.supabase_storage import StorageService
from app.services.embeddings.service import cosine_similarity, ensure_chunk_embeddings

logger = logging.getLogger(__name__)

_WHITESPACE_RE = re.compile(r"[ \t]+")
_SECTION_HEADING_RE = re.compile(
    r"^(?:\d+(?:\.\d+)*\.?\s+)?(abstract|introduction|related work|background|literature review|"
    r"methodology|methods|materials and methods|experimental setup|experiments|results|"
    r"discussion|limitations|conclusion|conclusions|future work|references)\b.*$",
    re.IGNORECASE,
)


@dataclass
class ExtractedChunk:
    chunk_index: int
    page_number: int
    section_title: Optional[str]
    content: str
    token_estimate: int


@dataclass
class RetrievedChunk:
    chunk: DocumentChunk
    score: float


def validate_pdf_bytes(filename: str, content: bytes, content_type: Optional[str] = None) -> None:
    settings = get_settings()
    if not filename.lower().endswith(".pdf"):
        raise ValueError("Only PDF files (.pdf) are supported.")
    if content_type and "pdf" not in content_type.lower() and content_type != "application/octet-stream":
        raise ValueError("Invalid file MIME type. Expected application/pdf.")
    if len(content) == 0:
        raise ValueError("Uploaded PDF file is empty.")
    if len(content) > settings.max_upload_bytes:
        raise ValueError(f"File exceeds the maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.")
    if not content[:8].startswith(b"%PDF-"):
        raise ValueError("File does not appear to be a valid PDF document.")


def _clean_page_text(raw: str) -> str:
    lines = []
    for line in raw.splitlines():
        cleaned = _WHITESPACE_RE.sub(" ", line).strip()
        if cleaned:
            lines.append(cleaned)
    return "\n".join(lines)


def extract_and_chunk_pdf(content: bytes) -> Tuple[int, str, str, Optional[str], List[ExtractedChunk]]:
    """
    Extracts text page-by-page using PyMuPDF and splits into section-aware chunks.
    Returns: (page_count, status, full_text, message, chunks)
    """
    try:
        doc = pymupdf.open(stream=content, filetype="pdf")
    except Exception as exc:
        logger.warning("PyMuPDF failed to open PDF: %s", type(exc).__name__)
        return 0, "failed", "", "Unable to parse PDF file. It may be corrupted or encrypted.", []

    try:
        if doc.is_encrypted:
            return doc.page_count, "failed", "", "Encrypted/password-protected PDFs cannot be extracted.", []

        page_count = doc.page_count
        if page_count == 0:
            return 0, "failed", "", "PDF contains zero pages.", []

        pages_text: List[Tuple[int, str]] = []
        total_chars = 0
        for idx in range(page_count):
            page = doc.load_page(idx)
            cleaned = _clean_page_text(page.get_text("text") or "")
            total_chars += len(cleaned)
            pages_text.append((idx + 1, cleaned))

        avg_chars = total_chars / max(page_count, 1)
        if total_chars < 100 or avg_chars < 40:
            return (
                page_count,
                "needs_ocr",
                "",
                "This PDF appears to be scanned or image-based with little extractable text. "
                "OCR is not configured in this deployment, so automated text extraction is unavailable.",
                [],
            )

        chunks: List[ExtractedChunk] = []
        current_section: Optional[str] = "Document Start"
        chunk_idx = 0
        max_chars = 1400
        overlap_chars = 200

        full_text_parts: List[str] = []
        for page_num, text in pages_text:
            if not text:
                continue
            full_text_parts.append(f"[Page {page_num}]\n{text}")
            lines = text.splitlines()
            buffer: List[str] = []
            buffer_len = 0

            for line in lines:
                if len(line) < 90 and _SECTION_HEADING_RE.match(line):
                    if buffer_len >= 200:
                        chunk_text = "\n".join(buffer).strip()
                        chunks.append(
                            ExtractedChunk(
                                chunk_index=chunk_idx,
                                page_number=page_num,
                                section_title=current_section,
                                content=chunk_text,
                                token_estimate=max(1, len(chunk_text) // 4),
                            )
                        )
                        chunk_idx += 1
                        buffer = []
                        buffer_len = 0
                    current_section = line[:250]

                buffer.append(line)
                buffer_len += len(line) + 1

                if buffer_len >= max_chars:
                    chunk_text = "\n".join(buffer).strip()
                    chunks.append(
                        ExtractedChunk(
                            chunk_index=chunk_idx,
                            page_number=page_num,
                            section_title=current_section,
                            content=chunk_text,
                            token_estimate=max(1, len(chunk_text) // 4),
                        )
                    )
                    chunk_idx += 1
                    # Keep tail overlap for continuity
                    tail = chunk_text[-overlap_chars:]
                    buffer = [tail] if tail else []
                    buffer_len = len(tail)

            if buffer:
                chunk_text = "\n".join(buffer).strip()
                if len(chunk_text) >= 40:
                    chunks.append(
                        ExtractedChunk(
                            chunk_index=chunk_idx,
                            page_number=page_num,
                            section_title=current_section,
                            content=chunk_text,
                            token_estimate=max(1, len(chunk_text) // 4),
                        )
                    )
                    chunk_idx += 1

        full_text = "\n\n".join(full_text_parts)
        return page_count, "extracted", full_text, "Text extracted successfully.", chunks
    finally:
        doc.close()


async def process_pdf_upload(
    db: Session,
    user_id: UUID,
    filename: str,
    content: bytes,
    content_type: Optional[str] = None,
    title: Optional[str] = None,
    paper_id: Optional[UUID] = None,
) -> UploadedDocument:
    validate_pdf_bytes(filename, content, content_type)
    page_count, status, full_text, message, extracted_chunks = extract_and_chunk_pdf(content)

    doc_record = UploadedDocument(
        user_id=user_id,
        paper_id=paper_id,
        title=(title or filename.rsplit(".", 1)[0])[:500],
        filename=filename[:500],
        storage_path="pending",
        file_size_bytes=len(content),
        mime_type="application/pdf",
        page_count=page_count,
        extraction_status=status,
        extraction_message=message,
        extracted_text=full_text[:200000] if full_text else None,
        is_private=True,
    )
    db.add(doc_record)
    db.flush()

    storage = StorageService()
    storage_path = storage.upload_private_document(
        user_id=str(user_id),
        doc_id=str(doc_record.id),
        filename=filename,
        content=content,
    )
    doc_record.storage_path = storage_path

    chunk_models: List[DocumentChunk] = []
    for ch in extracted_chunks:
        cm = DocumentChunk(
            document_id=doc_record.id,
            chunk_index=ch.chunk_index,
            page_number=ch.page_number,
            section_title=ch.section_title,
            content=ch.content,
            token_estimate=ch.token_estimate,
        )
        db.add(cm)
        chunk_models.append(cm)

    db.commit()
    db.refresh(doc_record)

    if chunk_models:
        embedded = await ensure_chunk_embeddings(db, chunk_models)
        if embedded:
            doc_record.embeddings_generated = True
            db.commit()
            db.refresh(doc_record)

    return doc_record


async def retrieve_relevant_chunks(
    db: Session,
    document_id: UUID,
    query: str,
    top_k: int = 5,
) -> List[RetrievedChunk]:
    chunks = list(
        db.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index)
        ).all()
    )
    if not chunks:
        return []

    # Try semantic embedding similarity if chunks have embeddings and provider is available
    emb_provider = get_embedding_provider()
    has_embeddings = any(c.embedding for c in chunks)
    if has_embeddings and emb_provider.is_available():
        try:
            q_vec = await emb_provider.embed_text(query)
            scored = [
                RetrievedChunk(chunk=c, score=round(cosine_similarity(q_vec, c.embedding), 4))
                for c in chunks
                if c.embedding
            ]
            scored.sort(key=lambda item: item.score, reverse=True)
            return [s for s in scored[:top_k] if s.score > 0.12]
        except EmbeddingUnavailableError:
            pass

    # Deterministic TF-IDF retrieval fallback across document chunks
    corpus = [c.content for c in chunks]
    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        matrix = vectorizer.fit_transform([query] + corpus)
        sims = sk_cosine(matrix[0:1], matrix[1:]).flatten()
        scored = [
            RetrievedChunk(chunk=c, score=round(float(sim), 4))
            for c, sim in zip(chunks, sims)
            if float(sim) > 0.02
        ]
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:top_k]
    except ValueError:
        return []