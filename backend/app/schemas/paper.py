from datetime import datetime
from typing import Dict, List, Literal, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class PaperAuthorOut(BaseModel):
    author_name: str
    external_author_id: Optional[str] = None
    orcid: Optional[str] = None
    institution: Optional[str] = None
    position: int = 0

    model_config = {"from_attributes": True}


class PaperOut(BaseModel):
    id: UUID
    external_id: str
    source: str
    doi: Optional[str] = None
    title: str
    abstract: Optional[str] = None
    publication_year: Optional[int] = None
    publication_date: Optional[str] = None
    venue: Optional[str] = None
    publication_type: Optional[str] = None
    fields_of_study: List[str] = Field(default_factory=list)
    citation_count: int = 0
    is_open_access: bool = False
    open_access_url: Optional[str] = None
    source_url: Optional[str] = None
    referenced_dois: List[str] = Field(default_factory=list)
    authors: List[PaperAuthorOut] = Field(default_factory=list)
    is_saved: bool = False
    similarity_score: Optional[float] = None

    model_config = {"from_attributes": True}


class PaperSearchResponse(BaseModel):
    query: str
    search_mode: str  # hybrid_semantic | keyword_fallback | metadata_filter
    semantic_available: bool
    notice: Optional[str] = None
    total: int
    page: int
    limit: int
    sources_queried: List[str]
    results: List[PaperOut]


class PaperCompareRequest(BaseModel):
    paper_ids: List[UUID] = Field(..., min_length=2, max_length=4)


class CitationExportOut(BaseModel):
    paper_id: UUID
    format: Literal["apa", "ieee", "bibtex"]
    citation: str
    missing_fields: List[str] = Field(default_factory=list)


class CollectionCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    color: str = Field(default="indigo", max_length=32)


class CollectionOut(BaseModel):
    id: UUID
    name: str
    description: Optional[str] = None
    color: str
    paper_count: int = 0
    papers: List[PaperOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class RecommendationOut(BaseModel):
    paper: PaperOut
    score: float
    reason: str
    signal_type: str  # semantic | interest_overlap | citation_tfidf

