import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin, utcnow
from app.database.types import EmbeddingVector, GUID, JSONType


class UploadedDocument(Base, TimestampMixin):
    __tablename__ = "uploaded_documents"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    paper_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("papers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    filename: Mapped[str] = mapped_column(String(500), nullable=False)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), default="application/pdf", nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extraction_status: Mapped[str] = mapped_column(
        String(40), default="pending", nullable=False
    )  # pending, extracted, needs_ocr, failed
    extraction_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extracted_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_private: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    embeddings_generated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    chunks: Mapped[List["DocumentChunk"]] = relationship(
        back_populates="document", cascade="all, delete-orphan", order_by="DocumentChunk.chunk_index"
    )
    analyses: Mapped[List["PaperAnalysis"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )
    questions: Mapped[List["DocumentQuestion"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("uploaded_documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    page_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    section_title: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    token_estimate: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    embedding: Mapped[Optional[List[float]]] = mapped_column(EmbeddingVector(384), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    document: Mapped["UploadedDocument"] = relationship(back_populates="chunks")


class PaperAnalysis(Base, TimestampMixin):
    __tablename__ = "paper_analyses"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    document_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("uploaded_documents.id", ondelete="CASCADE"), nullable=True, index=True
    )
    paper_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("papers.id", ondelete="CASCADE"), nullable=True, index=True
    )
    provider_used: Mapped[str] = mapped_column(String(100), nullable=False)
    model_used: Mapped[str] = mapped_column(String(200), nullable=False)
    short_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    detailed_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    research_problem: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    research_objectives: Mapped[List[str]] = mapped_column(JSONType(), default=list, nullable=False)
    methodology: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    dataset_info: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    main_findings: Mapped[List[str]] = mapped_column(JSONType(), default=list, nullable=False)
    contributions: Mapped[List[str]] = mapped_column(JSONType(), default=list, nullable=False)
    limitations: Mapped[List[str]] = mapped_column(JSONType(), default=list, nullable=False)
    future_directions: Mapped[List[str]] = mapped_column(JSONType(), default=list, nullable=False)
    keywords: Mapped[List[str]] = mapped_column(JSONType(), default=list, nullable=False)
    paper_stated_facts: Mapped[List[str]] = mapped_column(JSONType(), default=list, nullable=False)
    ai_interpretations: Mapped[List[str]] = mapped_column(JSONType(), default=list, nullable=False)

    document: Mapped[Optional["UploadedDocument"]] = relationship(back_populates="analyses")


class DocumentQuestion(Base):
    __tablename__ = "document_questions"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("uploaded_documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    citations: Mapped[List[Dict[str, Any]]] = mapped_column(JSONType(), default=list, nullable=False)
    provider_used: Mapped[str] = mapped_column(String(100), nullable=False)
    model_used: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    document: Mapped["UploadedDocument"] = relationship(back_populates="questions")


class ResearchQuestion(Base):
    __tablename__ = "research_questions"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic: Mapped[str] = mapped_column(String(500), nullable=False)
    seed_paper_ids: Mapped[List[str]] = mapped_column(JSONType(), default=list, nullable=False)
    analysis_payload: Mapped[Dict[str, Any]] = mapped_column(JSONType(), default=dict, nullable=False)
    provider_used: Mapped[str] = mapped_column(String(100), nullable=False)
    model_used: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

