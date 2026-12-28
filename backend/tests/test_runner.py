from io import StringIO

from app.ingest.collector import SEED_ARXIV_IDS
from app.ingest.models import (
    CandidateScore,
    CitationPair,
    CitationWarning,
    CollectorOptions,
    InternalCitationResult,
    PdfDownloadResult,
    SelectionResult,
)
from app.ingest.runner import run_collection


def test_dry_run_prints_review_data_but_does_not_write_or_download() -> None:
    selected = [
        CandidateScore(
            paper={
                "paper_id": "paper-1",
                "title": "Retrieval paper",
                "abstract": "Uses retrieval.",
                "year": 2024,
                "arxiv_id": "2401.00001",
            },
            seed_connection_count=2,
        )
    ]
    output = StringIO()
    writes: list[dict] = []

    run_collection(
        source=None,
        downloader=None,
        options=CollectorOptions(limit=18, dry_run=True),
        write_collection=lambda **kwargs: writes.append(kwargs),
        output=output,
        select=lambda source, limit: SelectionResult(
            selected=selected,
            citation_warnings=[
                CitationWarning(paper_id="paper-1", title="Retrieval paper", missing_count=2)
            ],
        ),
    )

    assert writes == []
    assert "Seed-connection histogram" in output.getvalue()
    assert "Selected papers by year" in output.getvalue()
    assert "Top selected papers:" in output.getvalue()
    assert "Lowest selected papers:" in output.getvalue()
    assert "- Rank 1 | Retrieval paper | 2024 | seed connections: 2" in output.getvalue()
    assert (
        "WARNING: seed citation list cut off for Retrieval paper (paper-1); "
        "2 citations were not fetched."
    ) in output.getvalue()
    assert "Dry run: no metadata, citation pairs, or PDFs were written." in output.getvalue()


def test_dry_run_prints_thirty_top_and_lowest_candidates() -> None:
    seeds = [
        CandidateScore(
            paper={
                "paper_id": f"seed-{index}",
                "title": f"Seed {index:02}",
                "abstract": "Uses retrieval.",
                "year": 2024,
                "arxiv_id": arxiv_id,
            },
            seed_connection_count=0,
        )
        for index, arxiv_id in enumerate(SEED_ARXIV_IDS)
    ]
    candidates = [
        CandidateScore(
            paper={
                "paper_id": f"paper-{index}",
                "title": f"Paper {index:02}",
                "abstract": "Uses retrieval.",
                "year": 2024,
                "arxiv_id": f"2501.{index:05}",
                "citation_count": 100 - index,
            },
            seed_connection_count=1,
        )
        for index in reversed(range(47))
    ]
    selected = [*seeds, *candidates]
    output = StringIO()

    run_collection(
        source=None,
        downloader=None,
        options=CollectorOptions(limit=65, dry_run=True),
        write_collection=lambda **kwargs: None,
        output=output,
        select=lambda source, limit: SelectionResult(selected=selected),
    )

    report = output.getvalue()
    top = report.split("Top selected papers:\n", 1)[1].split("Lowest selected papers:\n", 1)[0]
    lowest = report.split("Lowest selected papers:\n", 1)[1].split("Dry run:", 1)[0]
    top_lines = top.strip().splitlines()
    lowest_lines = lowest.strip().splitlines()
    assert len(top_lines) == 30
    assert top_lines[0].startswith("- Rank 1 | Paper 00 |")
    assert top_lines[-1].startswith("- Rank 30 | Paper 29 |")
    assert len(lowest_lines) == 30
    assert lowest_lines[0].startswith("- Rank 18 | Paper 17 |")
    assert lowest_lines[-1].startswith("- Rank 47 | Paper 46 |")
    assert all("Seed " not in line for line in lowest_lines)


def test_real_summary_prints_truncated_selected_reference_warning() -> None:
    selected = [
        CandidateScore(
            paper={
                "paper_id": "paper-1",
                "title": "Retrieval paper",
                "abstract": "Uses retrieval.",
                "year": 2024,
                "arxiv_id": "2401.00001",
            },
            seed_connection_count=1,
        ),
        CandidateScore(
            paper={
                "paper_id": "paper-2",
                "title": "Second retrieval paper",
                "abstract": "Uses retrieval.",
                "year": 2024,
                "arxiv_id": "2401.00002",
            },
            seed_connection_count=1,
        ),
    ]
    internal = InternalCitationResult(
        pairs=[CitationPair(citing_paper_id="paper-1", cited_paper_id="paper-2")],
        papers_with_links=2,
        reported_reference_count=5,
        references_with_records=1,
        papers_with_missing_records=1,
        reference_warnings=[
            CitationWarning(paper_id="paper-1", title="Retrieval paper", missing_count=4),
            CitationWarning(paper_id="paper-2", title="Second retrieval paper", missing_count=0),
        ],
    )

    class FakeDownloader:
        def download(self, paper) -> PdfDownloadResult:
            return PdfDownloadResult(
                paper_id=paper.paper_id, arxiv_id=paper.arxiv_id, status="skipped"
            )

    output = StringIO()
    run_collection(
        source=None,
        downloader=FakeDownloader(),
        options=CollectorOptions(limit=18),
        write_collection=lambda **kwargs: None,
        output=output,
        select=lambda source, limit: SelectionResult(selected=selected),
        collect_internal=lambda source, candidates: internal,
    )

    assert (
        "WARNING: reference list cut off for Retrieval paper (paper-1); "
        "4 references were not fetched."
    ) in output.getvalue()
    assert (
        "References: 1 of 5 have Semantic Scholar records; 1 paper affected "
        "(complete reference lists)."
    ) in output.getvalue()
    assert (
        "WARNING: reference pagination cut off for Second retrieval paper (paper-2); "
        "more references may be available beyond the result cap."
    ) in output.getvalue()
    assert "Papers with internal links: 2" in output.getvalue()
    assert "10 papers with the most internal citation links:" in output.getvalue()
    assert "- Retrieval paper | internal links: 1" in output.getvalue()
    assert "- Second retrieval paper | internal links: 1" in output.getvalue()


def test_real_summary_lists_each_failed_download_without_retrying() -> None:
    selected = [
        CandidateScore(
            paper={
                "paper_id": "paper-1",
                "title": "First retrieval paper",
                "abstract": "Uses retrieval.",
                "year": 2024,
                "arxiv_id": "2605.05409",
            },
            seed_connection_count=1,
        ),
        CandidateScore(
            paper={
                "paper_id": "paper-2",
                "title": "Second retrieval paper",
                "abstract": "Uses retrieval.",
                "year": 2024,
                "arxiv_id": "2603.07379",
            },
            seed_connection_count=1,
        ),
    ]

    class FakeDownloader:
        def __init__(self) -> None:
            self.calls: list[str] = []

        def download(self, paper) -> PdfDownloadResult:
            self.calls.append(paper.paper_id)
            details = {
                "paper-1": "HTTP Error 503: Service Unavailable",
                "paper-2": "Could not reach arXiv.\nCheck the connection.",
            }
            return PdfDownloadResult(
                paper_id=paper.paper_id,
                arxiv_id=paper.arxiv_id,
                status="failed",
                detail=details[paper.paper_id],
            )

    downloader = FakeDownloader()
    output = StringIO()
    run_collection(
        source=None,
        downloader=downloader,
        options=CollectorOptions(limit=18),
        write_collection=lambda **kwargs: None,
        output=output,
        select=lambda source, limit: SelectionResult(selected=selected),
        collect_internal=lambda source, candidates: InternalCitationResult(
            pairs=[],
            papers_with_links=0,
        ),
    )

    report = output.getvalue()
    assert "Failed downloads: 2" in report
    assert (
        "- ID: 2605.05409 | Title: First retrieval paper | "
        "Reason: HTTP Error 503: Service Unavailable"
    ) in report
    assert (
        "- ID: 2603.07379 | Title: Second retrieval paper | Reason: "
        "Could not reach arXiv. Check the connection."
    ) in report
    assert downloader.calls == ["paper-1", "paper-2"]
