"""Select a focused RAG corpus from the approved seed papers."""

import re
from collections import Counter
from collections.abc import Iterable, Sequence
from typing import Protocol

from app.ingest.models import (
    CandidateScore,
    CitationPair,
    CitationWarning,
    InternalCitationResult,
    LinkedPaperIds,
    PaperMetadata,
    SelectionResult,
)

SEED_ARXIV_IDS = (
    "2005.11401",
    "2002.08909",
    "2004.04906",
    "2007.01282",
    "2112.04426",
    "2208.03299",
    "2310.11511",
    "2401.15884",
    "2401.18059",
    "2404.16130",
    "2402.07630",
    "2405.14831",
    "2405.16506",
    "2309.15217",
    "2311.09476",
    "2408.08067",
    "2407.11005",
    "2312.10997",
)
YEAR_START = 2020
YEAR_END = 2026
TOPIC_PHRASES = (
    "graph rag",
    "graphrag",
    "vector search",
    "semantic search",
    "grounded generation",
)
RAG_WORD = re.compile(r"\bRAG\b")


class PaperSource(Protocol):
    def fetch_papers(self, paper_ids: Sequence[str]) -> list[PaperMetadata]: ...

    def fetch_references(self, paper: PaperMetadata) -> LinkedPaperIds: ...

    def fetch_citations(self, paper: PaperMetadata) -> LinkedPaperIds: ...


def collect_one_hop(source: PaperSource, limit: int) -> SelectionResult:
    """Fetch, filter and rank the approved seeds plus their one-hop neighbours."""
    if limit < len(SEED_ARXIV_IDS):
        raise ValueError(f"--limit must be at least the {len(SEED_ARXIV_IDS)} approved seeds.")

    seeds = source.fetch_papers([f"ARXIV:{arxiv_id}" for arxiv_id in SEED_ARXIV_IDS])
    if len(seeds) != len(SEED_ARXIV_IDS):
        raise ValueError("Semantic Scholar did not resolve every approved seed paper.")

    connections_by_candidate: dict[str, set[str]] = {}
    warnings: list[CitationWarning] = []
    for seed in seeds:
        references = source.fetch_references(seed)
        citations = source.fetch_citations(seed)
        for paper_id in [*references.paper_ids, *citations.paper_ids]:
            connections_by_candidate.setdefault(paper_id, set()).add(seed.paper_id)
        if citations.missing_count:
            warnings.append(
                CitationWarning(
                    paper_id=seed.paper_id,
                    title=seed.title,
                    missing_count=citations.missing_count,
                )
            )

    all_paper_ids = [seed.paper_id for seed in seeds]
    all_paper_ids.extend(connections_by_candidate)
    papers = source.fetch_papers(list(dict.fromkeys(all_paper_ids)))
    paper_by_id = {paper.paper_id: paper for paper in papers}
    missing_seed_ids = {seed.paper_id for seed in seeds} - set(paper_by_id)
    if missing_seed_ids:
        raise ValueError("Semantic Scholar omitted approved seed metadata in its batch response.")

    selected = rank_eligible_papers(
        papers=paper_by_id.values(),
        connections_by_candidate=connections_by_candidate,
        limit=limit,
        reserved_paper_ids=[seed.paper_id for seed in seeds],
    )
    return SelectionResult(selected=selected, citation_warnings=warnings)


def rank_eligible_papers(
    *,
    papers: Iterable[PaperMetadata],
    connections_by_candidate: dict[str, set[str]],
    limit: int,
    reserved_paper_ids: Sequence[str] = (),
) -> list[CandidateScore]:
    """Keep reserved papers first, then fill the limit with ranked eligible papers."""
    paper_by_id = {paper.paper_id: paper for paper in papers}
    reserved_ids = list(dict.fromkeys(reserved_paper_ids))
    reserved_id_set = set(reserved_ids)
    if len(reserved_ids) > limit:
        raise ValueError("The limit cannot be smaller than the number of reserved papers.")
    missing_reserved_ids = reserved_id_set - set(paper_by_id)
    if missing_reserved_ids:
        raise ValueError("Reserved papers are missing from the metadata response.")

    reserved = [paper_by_id[paper_id] for paper_id in reserved_ids]
    eligible = [
        paper
        for paper in paper_by_id.values()
        if paper.paper_id not in reserved_id_set and is_eligible(paper)
    ]
    reserved_scores = [
        CandidateScore(
            paper=paper,
            seed_connection_count=len(connections_by_candidate.get(paper.paper_id, set())),
        )
        for paper in reserved
    ]
    scored_candidates = [
        CandidateScore(
            paper=paper,
            seed_connection_count=len(connections_by_candidate.get(paper.paper_id, set())),
        )
        for paper in eligible
    ]
    ranked_candidates = sorted(
        scored_candidates,
        key=_candidate_rank_key,
    )
    return reserved_scores + ranked_candidates[: limit - len(reserved_scores)]


def rank_candidates(candidates: Iterable[CandidateScore]) -> list[CandidateScore]:
    """Sort selected papers using the same order as eligible candidates."""
    return sorted(candidates, key=_candidate_rank_key)


def _candidate_rank_key(candidate: CandidateScore) -> tuple[int, int, str, str]:
    return (
        -candidate.seed_connection_count,
        -candidate.paper.citation_count,
        candidate.paper.title.casefold(),
        candidate.paper.paper_id,
    )


def is_eligible(paper: PaperMetadata) -> bool:
    """Keep papers that can be downloaded and are demonstrably about retrieval/RAG."""
    if not paper.arxiv_id or not paper.abstract or not paper.year:
        return False
    if not YEAR_START <= paper.year <= YEAR_END:
        return False
    text = f"{paper.title}\n{paper.abstract}"
    lowered = text.casefold()
    return (
        "retriev" in lowered
        or RAG_WORD.search(text) is not None
        or any(phrase in lowered for phrase in TOPIC_PHRASES)
    )


def collect_internal_citations(
    source: PaperSource, selected: Sequence[CandidateScore]
) -> InternalCitationResult:
    """Fetch selected papers' references and retain only edges inside the selected corpus."""
    selected_ids = {candidate.paper.paper_id for candidate in selected}
    pairs: set[tuple[str, str]] = set()
    warnings: list[CitationWarning] = []
    reported_reference_count = 0
    references_with_records = 0
    papers_with_missing_records = 0
    for candidate in selected:
        references = source.fetch_references(candidate.paper)
        if references.paging_truncated:
            warnings.append(
                CitationWarning(
                    paper_id=candidate.paper.paper_id,
                    title=candidate.paper.title,
                    missing_count=references.missing_count,
                )
            )
        elif not references.paging_truncated:
            reported_reference_count += candidate.paper.reference_count
            references_with_records += len(references.paper_ids)
            if references.missing_count:
                papers_with_missing_records += 1
        for cited_paper_id in references.paper_ids:
            if cited_paper_id in selected_ids:
                pairs.add((candidate.paper.paper_id, cited_paper_id))

    citation_pairs = [
        CitationPair(citing_paper_id=citing_id, cited_paper_id=cited_id)
        for citing_id, cited_id in sorted(pairs)
    ]
    linked_paper_ids = {
        paper_id
        for pair in citation_pairs
        for paper_id in (pair.citing_paper_id, pair.cited_paper_id)
    }
    return InternalCitationResult(
        pairs=citation_pairs,
        papers_with_links=len(linked_paper_ids),
        reported_reference_count=reported_reference_count,
        references_with_records=references_with_records,
        papers_with_missing_records=papers_with_missing_records,
        reference_warnings=warnings,
    )


def seed_connection_histogram(selected: Sequence[CandidateScore]) -> dict[str, int]:
    """Group selected papers by distinct seed links for the dry-run review."""
    counts = Counter(candidate.seed_connection_count for candidate in selected)
    return {
        "0": counts[0],
        "1": counts[1],
        "2": counts[2],
        "3+": sum(count for score, count in counts.items() if score >= 3),
    }


def selected_papers_by_year(selected: Sequence[CandidateScore]) -> dict[int, int]:
    counts = Counter(candidate.paper.year for candidate in selected)
    return dict(sorted((year, count) for year, count in counts.items() if year is not None))


def most_connected_papers(
    selected: Sequence[CandidateScore], pairs: Sequence[CitationPair], limit: int = 10
) -> list[tuple[CandidateScore, int]]:
    """Return selected papers ordered by their total internal in- and out-links."""
    link_counts = Counter(
        paper_id for pair in pairs for paper_id in (pair.citing_paper_id, pair.cited_paper_id)
    )
    return sorted(
        ((candidate, link_counts[candidate.paper.paper_id]) for candidate in selected),
        key=lambda item: (-item[1], item[0].paper.title.casefold(), item[0].paper.paper_id),
    )[:limit]
