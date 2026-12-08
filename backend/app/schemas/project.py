from datetime import date, datetime
from typing import List, Literal, Optional
from uuid import UUID
from pydantic import BaseModel, Field
from app.schemas.paper import PaperOut


class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=300)
    description: Optional[str] = Field(default=None, max_length=3000)
    research_topic: str = Field(..., min_length=2, max_length=300)
    objectives: Optional[str] = Field(default=None, max_length=3000)
    visibility: Literal["private", "collaborators", "public"] = "private"
    start_date: Optional[date] = None
    expected_completion_date: Optional[date] = None


class ProjectUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=300)
    description: Optional[str] = None
    research_topic: Optional[str] = None
    objectives: Optional[str] = None
    visibility: Optional[Literal["private", "collaborators", "public"]] = None
    status: Optional[Literal["active", "completed", "archived"]] = None
    start_date: Optional[date] = None
    expected_completion_date: Optional[date] = None


class ProjectMemberInvite(BaseModel):
    user_id: UUID
    role: Literal["admin", "member"] = "member"


class ProjectMemberOut(BaseModel):
    id: UUID
    user_id: UUID
    full_name: str
    academic_role: str
    institution: Optional[str] = None
    role: str
    joined_at: datetime


class ProjectTaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    description: Optional[str] = None
    status: Literal["todo", "in_progress", "completed"] = "todo"
    priority: Literal["low", "medium", "high"] = "medium"
    assigned_to: Optional[UUID] = None
    due_date: Optional[date] = None
    is_milestone: bool = False


class ProjectTaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[Literal["todo", "in_progress", "completed"]] = None
    priority: Optional[Literal["low", "medium", "high"]] = None
    assigned_to: Optional[UUID] = None
    due_date: Optional[date] = None
    is_milestone: Optional[bool] = None


class ProjectTaskOut(BaseModel):
    id: UUID
    project_id: UUID
    title: str
    description: Optional[str] = None
    status: str
    priority: str
    assigned_to: Optional[UUID] = None
    assignee_name: Optional[str] = None
    due_date: Optional[date] = None
    is_milestone: bool
    created_at: datetime
    updated_at: datetime


class ProjectCommentCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)


class ProjectCommentOut(BaseModel):
    id: UUID
    project_id: UUID
    author_id: UUID
    author_name: str
    content: str
    created_at: datetime


class ProjectOut(BaseModel):
    id: UUID
    owner_id: UUID
    title: str
    description: Optional[str] = None
    research_topic: str
    objectives: Optional[str] = None
    visibility: str
    status: str
    start_date: Optional[date] = None
    expected_completion_date: Optional[date] = None
    my_role: Optional[str] = None
    members_count: int = 1
    tasks_total: int = 0
    tasks_completed: int = 0
    papers_count: int = 0
    created_at: datetime
    updated_at: datetime


class ProjectDetailOut(ProjectOut):
    members: List[ProjectMemberOut] = Field(default_factory=list)
    tasks: List[ProjectTaskOut] = Field(default_factory=list)
    comments: List[ProjectCommentOut] = Field(default_factory=list)
    papers: List[PaperOut] = Field(default_factory=list)


class ResearchNoteCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    content: str = Field(..., min_length=1, max_length=15000)
    paper_id: Optional[UUID] = None
    project_id: Optional[UUID] = None
    tags: List[str] = Field(default_factory=list)


class ResearchNoteUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    tags: Optional[List[str]] = None


class ResearchNoteOut(BaseModel):
    id: UUID
    paper_id: Optional[UUID] = None
    paper_title: Optional[str] = None
    project_id: Optional[UUID] = None
    title: str
    content: str
    tags: List[str]
    created_at: datetime
    updated_at: datetime

