import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin, utcnow
from app.database.types import EmbeddingVector, GUID, JSONType


class Paper(Base, TimestampMixin):
    __tablename__ = "papers"
    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uq_paper_source_external_id"),
        Index("ix_papers_doi", "doi"),
        Index("ix_papers_pub_year", "publication_year"),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    source: Mapped[str] = mapped_column(String(50), nullable=False)  # openalex, crossref, semantic_scholar, manual
    doi: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    abstract: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    publication_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    publication_date: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    venue: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    publication_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    fields_of_study: Mapped[List[str]] = mapped_column(JSONType(), default=list, nullable=False)
    citation_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_open_access: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    open_access_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    referenced_dois: Mapped[List[str]] = mapped_column(JSONType(), default=list, nullable=False)
    raw_metadata: Mapped[Dict[str, Any]] = mapped_column(JSONType(), default=dict, nullable=False)

    authors: Mapped[List["PaperAuthor"]] = relationship(
        back_populates="paper", cascade="all, delete-orphan", order_by="PaperAuthor.position"
    )
    embedding_record: Mapped[Optional["PaperEmbedding"]] = relationship(
        back_populates="paper", cascade="all, delete-orphan", uselist=False
    )


class PaperAuthor(Base):
    __tablename__ = "paper_authors"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    paper_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_name: Mapped[str] = mapped_column(String(300), nullable=False)
    external_author_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    orcid: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    institution: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    paper: Mapped["Paper"] = relationship(back_populates="authors")


class PaperEmbedding(Base, TimestampMixin):
    __tablename__ = "paper_embeddings"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    paper_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    model_name: Mapped[str] = mapped_column(String(200), nullable=False)
    embedding: Mapped[Optional[List[float]]] = mapped_column(EmbeddingVector(384), nullable=True)

    paper: Mapped["Paper"] = relationship(back_populates="embedding_record")


class SavedPaper(Base, TimestampMixin):
    __tablename__ = "saved_papers"
    __table_args__ = (
        UniqueConstraint("user_id", "paper_id", name="uq_saved_user_paper"),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    paper: Mapped["Paper"] = relationship()


class PaperView(Base):
    __tablename__ = "paper_views"
    __table_args__ = (
        UniqueConstraint("user_id", "paper_id", name="uq_paper_view_user_paper"),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    viewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    paper: Mapped["Paper"] = relationship()


class DismissedRecommendation(Base):
    __tablename__ = "dismissed_recommendations"
    __table_args__ = (
        UniqueConstraint("user_id", "paper_id", name="uq_dismissed_rec_user_paper"),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class PaperCollection(Base, TimestampMixin):
    __tablename__ = "paper_collections"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    color: Mapped[str] = mapped_column(String(32), default="indigo", nullable=False)

    items: Mapped[List["CollectionPaper"]] = relationship(
        back_populates="collection", cascade="all, delete-orphan"
    )


class CollectionPaper(Base):
    __tablename__ = "collection_papers"
    __table_args__ = (
        UniqueConstraint("collection_id", "paper_id", name="uq_collection_paper"),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    collection_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("paper_collections.id", ondelete="CASCADE"), nullable=False, index=True
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    collection: Mapped["PaperCollection"] = relationship(back_populates="items")
    paper: Mapped["Paper"] = relationship()

