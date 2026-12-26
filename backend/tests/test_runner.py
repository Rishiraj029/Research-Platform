from io import StringIO

from app.ingest.models import CandidateScore, CollectorOptions, SelectionResult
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
        select=lambda source, limit: SelectionResult(selected=selected),
    )

    assert writes == []
    assert "Seed-connection histogram" in output.getvalue()
    assert "Selected papers by year" in output.getvalue()
    assert "Dry run: no metadata, citation pairs, or PDFs were written." in output.getvalue()
