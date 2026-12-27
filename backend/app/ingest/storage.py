"""Deterministic JSONL output for the collector's selected corpus."""

import json
from collections.abc import Sequence
from pathlib import Path
from tempfile import NamedTemporaryFile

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
    temporary_path: Path | None = None
    try:
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            for record in records:
                temporary_file.write(json.dumps(record, sort_keys=True) + "\n")
        temporary_path.replace(path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
