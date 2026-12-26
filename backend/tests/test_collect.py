import sys
from types import SimpleNamespace

import app.ingest.collect as collect


def test_cli_runs_without_api_key_and_prints_slow_mode_warning(monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["collect", "--dry-run"])
    monkeypatch.setattr(
        collect,
        "Settings",
        lambda: SimpleNamespace(
            semantic_scholar_api_key=None,
            semantic_scholar_request_delay_seconds=None,
        ),
    )
    source_settings: dict[str, object] = {}

    class FakeClient:
        def __init__(self, *, api_key, cache, request_delay_seconds) -> None:
            del cache
            source_settings["api_key"] = api_key
            source_settings["request_delay_seconds"] = request_delay_seconds

    monkeypatch.setattr(collect, "SemanticScholarClient", FakeClient)
    monkeypatch.setattr(collect, "ArxivPdfDownloader", lambda **kwargs: None)
    monkeypatch.setattr(collect, "run_collection", lambda **kwargs: None)

    collect.main()

    assert source_settings == {"api_key": None, "request_delay_seconds": None}
    assert capsys.readouterr().out.splitlines()[0] == (
        "Running without API key: slower and may hit rate limits."
    )
