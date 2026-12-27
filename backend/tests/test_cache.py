import pytest

from app.ingest.cache import RawResponseCache


def test_raw_response_cache_returns_response_without_repeating_request(tmp_path) -> None:
    cache = RawResponseCache(tmp_path / "cache")
    request = "GET /paper/example/references?offset=0"
    response = {"data": [{"paperId": "one"}]}

    assert cache.get(request) is None

    cache.put(request, response)

    assert cache.get(request) == response
    assert len(list((tmp_path / "cache").glob("*.json"))) == 1


def test_failed_cache_write_keeps_previous_response_and_removes_temporary_file(tmp_path) -> None:
    cache = RawResponseCache(tmp_path / "cache")
    cache.put("first", {"data": ["original"]})

    with pytest.raises(TypeError):
        cache.put("first", {"unsupported": object()})

    assert cache.get("first") == {"data": ["original"]}
    assert list((tmp_path / "cache").glob("*.tmp")) == []
