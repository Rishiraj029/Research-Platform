from app.ingest.collector import (
    SEED_ARXIV_IDS,
    collect_internal_citations,
    collect_one_hop,
    is_eligible,
    most_connected_papers,
    rank_eligible_papers,
    seed_connection_histogram,
    selected_papers_by_year,
)
from app.ingest.models import CandidateScore, LinkedPaperIds, PaperMetadata


def paper(
    paper_id: str,
    *,
    title: str = "Paper",
    abstract: str | None = "This work studies retrieval.",
    year: int | None = 2024,
    arxiv_id: str | None = "2401.00001",
    citation_count: int = 0,
    reference_count: int = 0,
) -> PaperMetadata:
    return PaperMetadata(
        paper_id=paper_id,
        title=title,
        abstract=abstract,
        year=year,
        arxiv_id=arxiv_id,
        citation_count=citation_count,
        reference_count=reference_count,
    )


def test_topic_filter_needs_an_abstract_and_allows_only_approved_topic_signals() -> None:
    assert is_eligible(paper("stem", abstract="We retrieve useful passages."))
    assert is_eligible(paper("phrase", abstract="A semantic search system."))
    assert is_eligible(paper("rag", abstract="A RAG system."))
    assert not is_eligible(paper("lowercase", abstract="A rag system."))
    assert not is_eligible(paper("missing", abstract=None))
    assert not is_eligible(paper("bert", abstract="A Transformer language model."))


def test_ranking_uses_seed_connections_before_citation_count() -> None:
    one_link = paper("one", citation_count=10_000)
    two_links = paper("two", citation_count=1)

    selected = rank_eligible_papers(
        papers=[one_link, two_links],
        connections_by_candidate={"one": {"seed-a"}, "two": {"seed-a", "seed-b"}},
        limit=2,
    )

    assert [candidate.paper.paper_id for candidate in selected] == ["two", "one"]


def test_one_hop_keeps_all_seeds_then_fills_with_top_candidates() -> None:
    seeds = [
        paper(
            f"seed-{index}",
            title=f"Seed RAG paper {index}",
            arxiv_id=arxiv_id,
            citation_count=0,
        )
        for index, arxiv_id in enumerate(SEED_ARXIV_IDS)
    ]
    candidates = [
        paper("candidate-1", citation_count=300),
        paper("candidate-2", citation_count=200),
        paper("candidate-3", citation_count=100),
    ]
    papers_by_id = {
        **{f"ARXIV:{seed.arxiv_id}": seed for seed in seeds},
        **{seed.paper_id: seed for seed in seeds},
        **{candidate.paper_id: candidate for candidate in candidates},
    }

    class SeedSource:
        def fetch_papers(self, paper_ids):
            return [papers_by_id[paper_id] for paper_id in paper_ids if paper_id in papers_by_id]

        def fetch_references(self, current_paper):
            candidate_ids = (
                [candidate.paper_id for candidate in candidates]
                if current_paper.paper_id == seeds[0].paper_id
                else []
            )
            return LinkedPaperIds(paper_ids=candidate_ids)

        def fetch_citations(self, current_paper):
            del current_paper
            return LinkedPaperIds(paper_ids=[])

    selected = collect_one_hop(SeedSource(), limit=20).selected
    selected_ids = [candidate.paper.paper_id for candidate in selected]

    assert selected_ids[: len(seeds)] == [seed.paper_id for seed in seeds]
    assert selected_ids[len(seeds) :] == ["candidate-1", "candidate-2"]


def test_dry_run_summaries_count_connections_and_years() -> None:
    selected = [
        CandidateScore(paper=paper("zero", year=2020), seed_connection_count=0),
        CandidateScore(paper=paper("one", year=2024), seed_connection_count=1),
        CandidateScore(paper=paper("two", year=2024), seed_connection_count=2),
        CandidateScore(paper=paper("three", year=2025), seed_connection_count=3),
    ]

    assert seed_connection_histogram(selected) == {"0": 1, "1": 1, "2": 1, "3+": 1}
    assert selected_papers_by_year(selected) == {2020: 1, 2024: 2, 2025: 1}


class FakeSource:
    def __init__(self) -> None:
        self.links = {
            "a": LinkedPaperIds(paper_ids=["b", "outside"]),
            "b": LinkedPaperIds(paper_ids=["a"]),
        }

    def fetch_references(self, current_paper: PaperMetadata) -> LinkedPaperIds:
        return self.links[current_paper.paper_id]


def test_internal_citations_keep_only_selected_papers_and_rank_link_counts() -> None:
    selected = [
        CandidateScore(paper=paper("a"), seed_connection_count=2),
        CandidateScore(paper=paper("b"), seed_connection_count=1),
    ]

    result = collect_internal_citations(FakeSource(), selected)
    top_papers = most_connected_papers(selected, result.pairs)

    assert [(pair.citing_paper_id, pair.cited_paper_id) for pair in result.pairs] == [
        ("a", "b"),
        ("b", "a"),
    ]
    assert result.papers_with_links == 2
    assert [(candidate.paper.paper_id, count) for candidate, count in top_papers] == [
        ("a", 2),
        ("b", 2),
    ]


def test_internal_citations_report_truncated_reference_lists() -> None:
    class TruncatedSource:
        def fetch_references(self, current_paper: PaperMetadata) -> LinkedPaperIds:
            missing_count = 0 if current_paper.paper_id == "a" else 3
            return LinkedPaperIds(
                paper_ids=[],
                missing_count=missing_count,
                paging_truncated=True,
            )

    selected = [
        CandidateScore(paper=paper("a", title="Paper A"), seed_connection_count=1),
        CandidateScore(paper=paper("b", title="Paper B"), seed_connection_count=1),
    ]

    result = collect_internal_citations(TruncatedSource(), selected)

    assert [
        (warning.paper_id, warning.title, warning.missing_count)
        for warning in result.reference_warnings
    ] == [
        ("a", "Paper A", 0),
        ("b", "Paper B", 3),
    ]
    assert result.reported_reference_count == 0
    assert result.references_with_records == 0
    assert result.papers_with_missing_records == 0


def test_internal_citations_aggregate_unresolved_ids_without_cutoff_warnings() -> None:
    class CompleteSource:
        def fetch_references(self, current_paper: PaperMetadata) -> LinkedPaperIds:
            if current_paper.paper_id == "a":
                return LinkedPaperIds(paper_ids=["b"], missing_count=2)
            return LinkedPaperIds(paper_ids=[], missing_count=2)

    selected = [
        CandidateScore(
            paper=paper("a", title="Paper A", reference_count=3),
            seed_connection_count=1,
        ),
        CandidateScore(
            paper=paper("b", title="Paper B", reference_count=2),
            seed_connection_count=1,
        ),
    ]

    result = collect_internal_citations(CompleteSource(), selected)

    assert result.reported_reference_count == 5
    assert result.references_with_records == 1
    assert result.papers_with_missing_records == 2
    assert result.reference_warnings == []
