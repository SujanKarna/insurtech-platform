
from typing import Literal

from pydantic import BaseModel, Field


class RAGQueryRequest(BaseModel):
    """Request schema for a RAG query."""

    question: str = Field(
        min_length=1,
        description="Question about the GDV AUB 2020 document.",
    )

    response_language: Literal["English", "German"] = "English"

    top_k: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Number of document chunks to retrieve.",
    )

    score_threshold: float | None = Field(
        default=None,
        ge=-1.0,
        le=1.0,
        description="Optional minimum cosine similarity score.",
    )


class SourceReference(BaseModel):
    """Metadata for a retrieved document chunk."""

    source_id: int
    chunk_id: str | None = None
    document_id: str | None = None
    section_number: str | None = None
    section_title: str | None = None
    section_path: list[str] = Field(default_factory=list)
    page_start: int | None = None
    page_end: int | None = None
    score: float | None = None


class RAGQueryResponse(BaseModel):
    """Response schema for a RAG query."""

    question: str
    response_language: Literal["English", "German"]
    answer: str
    sources: list[SourceReference] = Field(default_factory=list)


class HealthResponse(BaseModel):
    """API health response."""

    status: str
    rag_pipeline: str
