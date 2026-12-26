"""Validated data passed between the paper collector's small modules."""

from pydantic import BaseModel, Field


class PaperMetadata(BaseModel):
    paper_id: str
    title: str
    abstract: str | None = None
    year: int | None = None
    arxiv_id: str | None = None
    citation_count: int = 0
    reference_count: int = 0


class LinkedPaperIds(BaseModel):
    paper_ids: list[str]
    missing_count: int = Field(ge=0, default=0)


class CitationPair(BaseModel):
    citing_paper_id: str
    cited_paper_id: str


class CandidateScore(BaseModel):
    paper: PaperMetadata
    seed_connection_count: int = Field(ge=0)
