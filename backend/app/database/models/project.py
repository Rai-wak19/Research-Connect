import uuid
from datetime import date, datetime
from typing import Any, Dict, List, Optional
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin, utcnow
from app.database.types import GUID, JSONType


class ResearchProject(Base, TimestampMixin):
    __tablename__ = "research_projects"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    research_topic: Mapped[str] = mapped_column(String(300), nullable=False)
    objectives: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    visibility: Mapped[str] = mapped_column(
        String(32), default="private", nullable=False
    )  # private, collaborators, public
    status: Mapped[str] = mapped_column(
        String(32), default="active", nullable=False
    )  # active, completed, archived
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    expected_completion_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    members: Mapped[List["ProjectMember"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    papers: Mapped[List["ProjectPaper"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    tasks: Mapped[List["ProjectTask"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    comments: Mapped[List["ProjectComment"]] = relationship(
        back_populates="project", cascade="all, delete-orphan", order_by="ProjectComment.created_at"
    )


class ProjectMember(Base):
    __tablename__ = "project_members"
    __table_args__ = (
        UniqueConstraint("project_id", "user_id", name="uq_project_member"),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("research_projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(32), default="member", nullable=False)  # owner, admin, member
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    project: Mapped["ResearchProject"] = relationship(back_populates="members")
    profile: Mapped["Profile"] = relationship()


class ProjectPaper(Base):
    __tablename__ = "project_papers"
    __table_args__ = (
        UniqueConstraint("project_id", "paper_id", name="uq_project_paper"),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("research_projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    added_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    project: Mapped["ResearchProject"] = relationship(back_populates="papers")
    paper: Mapped["Paper"] = relationship()


class ProjectTask(Base, TimestampMixin):
    __tablename__ = "project_tasks"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("research_projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), default="todo", nullable=False
    )  # todo, in_progress, completed
    priority: Mapped[str] = mapped_column(String(32), default="medium", nullable=False)
    assigned_to: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True
    )
    due_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_milestone: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    project: Mapped["ResearchProject"] = relationship(back_populates="tasks")


class ProjectComment(Base, TimestampMixin):
    __tablename__ = "project_comments"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("research_projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)

    project: Mapped["ResearchProject"] = relationship(back_populates="comments")
    author: Mapped["Profile"] = relationship()


class ResearchNote(Base, TimestampMixin):
    __tablename__ = "research_notes"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    paper_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("papers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("research_projects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    tags: Mapped[List[str]] = mapped_column(JSONType(), default=list, nullable=False)


class ProposalDraft(Base, TimestampMixin):
    __tablename__ = "proposal_drafts"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("research_projects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    research_topic: Mapped[str] = mapped_column(String(400), nullable=False)
    research_problem: Mapped[str] = mapped_column(Text, nullable=False)
    research_objectives: Mapped[str] = mapped_column(Text, nullable=False)
    research_field: Mapped[str] = mapped_column(String(200), nullable=False)
    preferred_methodology: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)

    proposed_title: Mapped[str] = mapped_column(String(500), nullable=False)
    background: Mapped[str] = mapped_column(Text, nullable=False)
    problem_statement: Mapped[str] = mapped_column(Text, nullable=False)
    objectives_section: Mapped[str] = mapped_column(Text, nullable=False)
    research_questions: Mapped[List[str]] = mapped_column(JSONType(), default=list, nullable=False)
    methodology_section: Mapped[str] = mapped_column(Text, nullable=False)
    expected_contributions: Mapped[str] = mapped_column(Text, nullable=False)
    preliminary_references: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSONType(), default=list, nullable=False
    )
    provider_used: Mapped[str] = mapped_column(String(100), default="template", nullable=False)
    model_used: Mapped[str] = mapped_column(String(200), default="none", nullable=False)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

