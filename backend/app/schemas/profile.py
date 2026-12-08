from datetime import datetime
from typing import List, Literal, Optional
from uuid import UUID
from pydantic import BaseModel, Field

AcademicRole = Literal[
    "Student",
    "Undergraduate Researcher",
    "Postgraduate Researcher",
    "Lecturer",
    "Academic Staff",
    "Independent Researcher",
]


class ResearchInterestOut(BaseModel):
    id: UUID
    topic: str
    weight: float

    model_config = {"from_attributes": True}


class ProfileBase(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=255)
    avatar_url: Optional[str] = None
    institution: Optional[str] = Field(default=None, max_length=255)
    department: Optional[str] = Field(default=None, max_length=255)
    academic_role: AcademicRole = "Student"
    areas_of_specialization: List[str] = Field(default_factory=list)
    bio: Optional[str] = Field(default=None, max_length=3000)
    academic_skills: List[str] = Field(default_factory=list)
    collaboration_interests: List[str] = Field(default_factory=list)
    discoverable: bool = True


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    avatar_url: Optional[str] = None
    institution: Optional[str] = Field(default=None, max_length=255)
    department: Optional[str] = Field(default=None, max_length=255)
    academic_role: Optional[AcademicRole] = None
    areas_of_specialization: Optional[List[str]] = None
    bio: Optional[str] = Field(default=None, max_length=3000)
    academic_skills: Optional[List[str]] = None
    collaboration_interests: Optional[List[str]] = None
    research_interests: Optional[List[str]] = None
    discoverable: Optional[bool] = None
    onboarding_completed: Optional[bool] = None


class OnboardingRequest(ProfileBase):
    research_interests: List[str] = Field(default_factory=list)


class ProfileOut(BaseModel):
    id: UUID
    email: Optional[str] = None
    full_name: str
    avatar_url: Optional[str] = None
    institution: Optional[str] = None
    department: Optional[str] = None
    academic_role: str
    areas_of_specialization: List[str]
    bio: Optional[str] = None
    academic_skills: List[str]
    collaboration_interests: List[str]
    discoverable: bool
    onboarding_completed: bool
    research_interests: List[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class PublicProfileOut(BaseModel):
    id: UUID
    full_name: str
    avatar_url: Optional[str] = None
    institution: Optional[str] = None
    department: Optional[str] = None
    academic_role: str
    areas_of_specialization: List[str]
    bio: Optional[str] = None
    academic_skills: List[str]
    collaboration_interests: List[str]
    research_interests: List[str] = Field(default_factory=list)
    public_projects_count: int = 0
    match_score: Optional[float] = None
    match_reason: Optional[str] = None
    connection_status: Optional[str] = None  # none, connected, pending_sent, pending_received

