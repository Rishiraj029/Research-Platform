import sys
from types import SimpleNamespace

import app.ingest.collect as collect
from app.ingest.semantic_scholar import SemanticScholarRateLimitError


def test_cli_requires_api_key_before_creating_clients(monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["collect", "--dry-run"])
    monkeypatch.setattr(
        collect,
        "Settings",
        lambda: SimpleNamespace(semantic_scholar_api_key=None),
    )

    def should_not_be_called(**kwargs):
        raise AssertionError(f"Client setup must stop before this call: {kwargs}")

    monkeypatch.setattr(collect, "RawResponseCache", should_not_be_called)
    monkeypatch.setattr(collect, "SemanticScholarClient", should_not_be_called)
    monkeypatch.setattr(collect, "ArxivPdfDownloader", should_not_be_called)

    exit_code = collect.main()

    assert exit_code == 1
    error_output = capsys.readouterr().err
    assert "SEMANTIC_SCHOLAR_API_KEY" in error_output
    assert ".env.example" in error_output


def test_cli_stops_cleanly_after_rate_limit_exhaustion(monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["collect", "--dry-run"])
    monkeypatch.setattr(
        collect,
        "Settings",
        lambda: SimpleNamespace(semantic_scholar_api_key="test-key"),
    )
    monkeypatch.setattr(
        collect,
        "SemanticScholarClient",
        lambda **kwargs: object() if kwargs["api_key"] == "test-key" else None,
    )
    monkeypatch.setattr(collect, "ArxivPdfDownloader", lambda **kwargs: None)

    def rate_limited_run(**kwargs) -> None:
        raise SemanticScholarRateLimitError("test rate limit")

    monkeypatch.setattr(collect, "run_collection", rate_limited_run)

    exit_code = collect.main()

    assert exit_code == 1
    stderr = capsys.readouterr().err
    assert "Fetched responses remain cached; re-run to continue." in stderr
    assert "Traceback" not in stderr
