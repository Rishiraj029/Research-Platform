from io import StringIO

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
    assert "- Retrieval paper | 2024 | seed connections: 2" in output.getvalue()
    assert "2 citations were not fetched." in output.getvalue()
    assert "Dry run: no metadata, citation pairs, or PDFs were written." in output.getvalue()


def test_dry_run_prints_thirty_top_and_lowest_candidates() -> None:
    selected = [
        CandidateScore(
            paper={
                "paper_id": f"paper-{index}",
                "title": f"Paper {index:02}",
                "abstract": "Uses retrieval.",
                "year": 2024,
                "arxiv_id": f"2401.{index:05}",
            },
            seed_connection_count=1,
        )
        for index in range(65)
    ]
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
    assert top_lines[0].startswith("- Paper 00 |")
    assert top_lines[-1].startswith("- Paper 29 |")
    assert len(lowest_lines) == 30
    assert lowest_lines[0].startswith("- Paper 35 |")
    assert lowest_lines[-1].startswith("- Paper 64 |")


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
        reference_warnings=[
            CitationWarning(paper_id="paper-1", title="Retrieval paper", missing_count=4)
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
    assert "Papers with internal links: 2" in output.getvalue()
    assert "10 papers with the most internal citation links:" in output.getvalue()
    assert "- Retrieval paper | internal links: 1" in output.getvalue()
    assert "- Second retrieval paper | internal links: 1" in output.getvalue()
