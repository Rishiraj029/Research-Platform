"""Validated data passed between the paper collector's small modules."""

from typing import Literal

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
    paging_truncated: bool = False


class CitationPair(BaseModel):
    citing_paper_id: str
    cited_paper_id: str


class CandidateScore(BaseModel):
    paper: PaperMetadata
    seed_connection_count: int = Field(ge=0)


class CitationWarning(BaseModel):
    paper_id: str
    title: str
    missing_count: int = Field(ge=0)


class SelectionResult(BaseModel):
    selected: list[CandidateScore]
    citation_warnings: list[CitationWarning] = Field(default_factory=list)


class InternalCitationResult(BaseModel):
    pairs: list[CitationPair]
    papers_with_links: int = Field(ge=0)
    reported_reference_count: int = Field(ge=0, default=0)
    references_with_records: int = Field(ge=0, default=0)
    papers_with_missing_records: int = Field(ge=0, default=0)
    reference_warnings: list[CitationWarning] = Field(default_factory=list)


class CollectorOptions(BaseModel):
    limit: int = Field(default=500, ge=18)
    dry_run: bool = False


class PdfDownloadResult(BaseModel):
    paper_id: str
    arxiv_id: str
    status: Literal["downloaded", "skipped", "failed"]
    detail: str | None = None
