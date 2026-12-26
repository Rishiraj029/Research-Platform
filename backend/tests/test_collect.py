import sys
from types import SimpleNamespace

import pytest

import app.ingest.collect as collect


def test_missing_api_key_error_points_to_repository_root_env(monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["collect", "--dry-run"])
    monkeypatch.setattr(collect, "Settings", lambda: SimpleNamespace(semantic_scholar_api_key=None))

    with pytest.raises(SystemExit) as error:
        collect.main()

    assert error.value.code == 2
    assert (
        "SEMANTIC_SCHOLAR_API_KEY is required; add it to the repository-root .env file"
        in capsys.readouterr().err
    )
