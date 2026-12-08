from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class ResearchGapRequest(BaseModel):
    topic: str = Field(..., min_length=2, max_length=400)
    paper_ids: List[UUID] = Field(default_factory=list)
    max_papers: int = Field(default=12, ge=3, le=20)


class GapDirectionOut(BaseModel):
    direction: str
    explanation: str
    supporting_papers: List[Dict[str, Any]]
    evidence_from_literature: str
    relevant_limitations: List[str]
    suggested_research_question: str
    potential_methodology: str
    evidence_strength: str  # exploratory | moderate | strong_in_retrieved_set


class ResearchGapRunOut(BaseModel):
    id: UUID
    topic: str
    disclaimer: str
    papers_analyzed_count: int
    recurring_themes: List[str] = Field(default_factory=list)
    common_methodologies: List[str] = Field(default_factory=list)
    frequently_studied_problems: List[str] = Field(default_factory=list)
    stated_limitations: List[str] = Field(default_factory=list)
    potential_gaps: List[GapDirectionOut] = Field(default_factory=list)
    recommended_papers: List[Dict[str, Any]] = Field(default_factory=list)
    provider_used: str
    model_used: str
    created_at: datetime


class GraphNodeOut(BaseModel):
    id: str
    label: str
    node_type: str  # paper | author | topic | institution
    metadata: Dict[str, Any] = Field(default_factory=dict)


class GraphEdgeOut(BaseModel):
    source: str
    target: str
    relationship: str  # authored_by | covers_topic | affiliated_with | cites | similar_topic
    is_inferred: bool = False


class KnowledgeGraphOut(BaseModel):
    nodes: List[GraphNodeOut]
    edges: List[GraphEdgeOut]
    stats: Dict[str, Any]


class ProposalGenerateRequest(BaseModel):
    project_id: Optional[UUID] = None
    research_topic: str = Field(..., min_length=3, max_length=400)
    research_problem: str = Field(..., min_length=5, max_length=2000)
    research_objectives: str = Field(..., min_length=5, max_length=2000)
    research_field: str = Field(..., min_length=2, max_length=200)
    preferred_methodology: Optional[str] = Field(default=None, max_length=300)
    paper_ids: List[UUID] = Field(default_factory=list)


class ProposalDraftUpdate(BaseModel):
    proposed_title: Optional[str] = None
    background: Optional[str] = None
    problem_statement: Optional[str] = None
    objectives_section: Optional[str] = None
    research_questions: Optional[List[str]] = None
    methodology_section: Optional[str] = None
    expected_contributions: Optional[str] = None


class ProposalDraftOut(BaseModel):
    id: UUID
    project_id: Optional[UUID] = None
    research_topic: str
    research_problem: str
    research_objectives: str
    research_field: str
    preferred_methodology: Optional[str] = None
    proposed_title: str
    background: str
    problem_statement: str
    objectives_section: str
    research_questions: List[str]
    methodology_section: str
    expected_contributions: str
    preliminary_references: List[Dict[str, Any]]
    provider_used: str
    model_used: str
    is_ai_generated: bool
    review_notice: str = "Draft requiring human academic review and verification."
    created_at: datetime
    updated_at: datetime

