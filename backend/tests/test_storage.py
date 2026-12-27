import json
from pathlib import Path

import pytest

from app.ingest.models import CandidateScore, CitationPair, PaperMetadata
from app.ingest.storage import _write_jsonl, write_collection


def test_write_collection_replaces_previous_results_without_duplicates(tmp_path) -> None:
    selected = [
        CandidateScore(
            paper=PaperMetadata(
                paper_id="paper-1",
                title="Retrieval paper",
                abstract="Uses retrieval.",
                year=2024,
                arxiv_id="2401.00001",
            ),
            seed_connection_count=1,
        )
    ]
    pairs = [CitationPair(citing_paper_id="paper-1", cited_paper_id="paper-2")]

    write_collection(data_directory=tmp_path, selected=selected, citation_pairs=pairs)
    write_collection(data_directory=tmp_path, selected=selected, citation_pairs=pairs)

    papers = (tmp_path / "papers.jsonl").read_text(encoding="utf-8").splitlines()
    links = (tmp_path / "citation_pairs.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["paper_id"] for line in papers] == ["paper-1"]
    assert [json.loads(line) for line in links] == [
        {"cited_paper_id": "paper-2", "citing_paper_id": "paper-1"}
    ]


def test_failed_jsonl_replace_keeps_previous_file_and_cleans_temporary_file(
    tmp_path, monkeypatch
) -> None:
    path = tmp_path / "papers.jsonl"
    path.write_text('{"existing": true}\n', encoding="utf-8")

    def fail_replace(self, target):
        raise OSError("replacement failed")

    monkeypatch.setattr(Path, "replace", fail_replace)

    with pytest.raises(OSError, match="replacement failed"):
        _write_jsonl(path, [{"paper_id": "new"}])

    assert path.read_text(encoding="utf-8") == '{"existing": true}\n'
    assert list(tmp_path.glob("*.tmp")) == []
