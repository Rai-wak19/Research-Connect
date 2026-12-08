from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class DocumentChunkOut(BaseModel):
    id: UUID
    chunk_index: int
    page_number: int
    section_title: Optional[str] = None
    content: str

    model_config = {"from_attributes": True}


class UploadedDocumentOut(BaseModel):
    id: UUID
    paper_id: Optional[UUID] = None
    title: str
    filename: str
    file_size_bytes: int
    page_count: int
    extraction_status: str
    extraction_message: Optional[str] = None
    is_private: bool
    embeddings_generated: bool
    chunk_count: int = 0
    created_at: datetime
    updated_at: datetime


class PaperAnalysisOut(BaseModel):
    id: UUID
    document_id: Optional[UUID] = None
    paper_id: Optional[UUID] = None
    provider_used: str
    model_used: str
    short_summary: Optional[str] = None
    detailed_summary: Optional[str] = None
    research_problem: Optional[str] = None
    research_objectives: List[str] = Field(default_factory=list)
    methodology: Optional[str] = None
    dataset_info: Optional[str] = None
    main_findings: List[str] = Field(default_factory=list)
    contributions: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)
    future_directions: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    paper_stated_facts: List[str] = Field(default_factory=list)
    ai_interpretations: List[str] = Field(default_factory=list)
    created_at: datetime


class AnalyzePaperRequest(BaseModel):
    document_id: Optional[UUID] = None
    paper_id: Optional[UUID] = None


class AskDocumentRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1500)


class CitationReferenceOut(BaseModel):
    chunk_id: UUID
    page_number: int
    section_title: Optional[str] = None
    excerpt: str
    relevance_score: float


class DocumentQuestionOut(BaseModel):
    id: UUID
    document_id: UUID
    question: str
    answer: str
    citations: List[CitationReferenceOut] = Field(default_factory=list)
    provider_used: str
    model_used: str
    created_at: datetime

