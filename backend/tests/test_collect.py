import sys
from types import SimpleNamespace

import pytest

import app.ingest.collect as collect
from app.ingest.semantic_scholar import SemanticScholarRateLimitError


def test_cli_runs_without_api_key_and_prints_slow_mode_warning(monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["collect", "--dry-run"])
    monkeypatch.setattr(
        collect,
        "Settings",
        lambda: SimpleNamespace(
            semantic_scholar_api_key=None,
            semantic_scholar_request_delay_seconds=2.5,
        ),
    )
    source_settings: dict[str, object] = {}
    run_calls: list[dict[str, object]] = []

    class FakeClient:
        def __init__(self, *, api_key, cache, request_delay_seconds) -> None:
            del cache
            source_settings["api_key"] = api_key
            source_settings["request_delay_seconds"] = request_delay_seconds

    monkeypatch.setattr(collect, "SemanticScholarClient", FakeClient)
    monkeypatch.setattr(collect, "ArxivPdfDownloader", lambda **kwargs: None)

    def run_with_fake_client(**kwargs) -> None:
        run_calls.append(kwargs)

    monkeypatch.setattr(collect, "run_collection", run_with_fake_client)

    collect.main()

    assert source_settings == {"api_key": None, "request_delay_seconds": 2.5}
    assert len(run_calls) == 1
    assert capsys.readouterr().out.splitlines()[0] == (
        "Running without API key: slower and may hit rate limits."
    )


def test_cli_stops_cleanly_after_rate_limit_exhaustion(monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["collect", "--dry-run"])
    monkeypatch.setattr(
        collect,
        "Settings",
        lambda: SimpleNamespace(
            semantic_scholar_api_key=None,
            semantic_scholar_request_delay_seconds=None,
        ),
    )
    monkeypatch.setattr(collect, "SemanticScholarClient", lambda **kwargs: object())
    monkeypatch.setattr(collect, "ArxivPdfDownloader", lambda **kwargs: None)

    def rate_limited_run(**kwargs) -> None:
        raise SemanticScholarRateLimitError("test rate limit")

    monkeypatch.setattr(collect, "run_collection", rate_limited_run)

    with pytest.raises(SystemExit) as error:
        collect.main()

    assert error.value.code == 1
    stderr = capsys.readouterr().err
    assert "Fetched responses remain cached; re-run to continue." in stderr
    assert "Traceback" not in stderr
