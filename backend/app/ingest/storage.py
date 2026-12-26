"""Deterministic JSONL output for the collector's selected corpus."""

import json
from collections.abc import Sequence
from pathlib import Path

from app.ingest.models import CandidateScore, CitationPair


def write_collection(
    *,
    data_directory: Path,
    selected: Sequence[CandidateScore],
    citation_pairs: Sequence[CitationPair],
) -> None:
    """Replace generated files so reruns cannot append duplicates."""
    _write_jsonl(
        data_directory / "papers.jsonl",
        [
            {
                **candidate.paper.model_dump(mode="json"),
                "seed_connection_count": candidate.seed_connection_count,
            }
            for candidate in selected
        ],
    )
    _write_jsonl(
        data_directory / "citation_pairs.jsonl",
        [pair.model_dump(mode="json") for pair in citation_pairs],
    )


def _write_jsonl(path: Path, records: Sequence[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = "".join(json.dumps(record, sort_keys=True) + "\n" for record in records)
    path.write_text(content, encoding="utf-8")
