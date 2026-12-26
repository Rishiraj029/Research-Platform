from app.ingest.cache import RawResponseCache


def test_raw_response_cache_returns_response_without_repeating_request(tmp_path) -> None:
    cache = RawResponseCache(tmp_path / "cache")
    request = "GET /paper/example/references?offset=0"
    response = {"data": [{"paperId": "one"}]}

    assert cache.get(request) is None

    cache.put(request, response)

    assert cache.get(request) == response
    assert len(list((tmp_path / "cache").glob("*.json"))) == 1


def test_raw_response_cache_clear_removes_only_cached_responses(tmp_path) -> None:
    cache = RawResponseCache(tmp_path / "cache")
    cache.put("first", {"data": []})
    cache.put("second", {"data": []})

    assert cache.clear() == 2
    assert cache.get("first") is None
