import pytest

from app.ingest import semantic_scholar
from app.ingest.cache import RawResponseCache
from app.ingest.models import PaperMetadata
from app.ingest.semantic_scholar import (
    MAX_RETRY_DELAY_SECONDS,
    REQUEST_INTERVAL_SECONDS,
    HttpResponse,
    SemanticScholarClient,
    SemanticScholarError,
    SemanticScholarRateLimitError,
    _NoRedirectHandler,
    _retry_delay,
    _urlopen_transport,
)


class FakeTransport:
    def __init__(self, responses: list[HttpResponse]) -> None:
        self.responses = responses
        self.calls = 0
        self.headers: list[dict[str, str]] = []
        self.urls: list[str] = []

    def __call__(self, method, url, headers, body) -> HttpResponse:
        del method, body
        assert url.startswith("https://api.semanticscholar.org/")
        self.urls.append(url)
        self.headers.append(headers)
        response = self.responses[self.calls]
        self.calls += 1
        return response


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.waits: list[float] = []

    def sleep(self, seconds: float) -> None:
        self.waits.append(seconds)
        self.now += seconds

    def monotonic(self) -> float:
        return self.now


def test_fetch_papers_uses_cached_raw_response(tmp_path) -> None:
    transport = FakeTransport(
        [
            HttpResponse(
                200,
                {},
                [
                    {
                        "paperId": "paper-1",
                        "title": "Retrieval paper",
                        "abstract": "Uses retrieval.",
                        "year": 2024,
                        "externalIds": {"ArXiv": "2401.00001"},
                        "citationCount": 12,
                        "referenceCount": 3,
                    }
                ],
            )
        ]
    )
    cache = RawResponseCache(tmp_path / "cache")
    client = SemanticScholarClient(
        api_key="test-key",
        cache=cache,
        transport=transport,
    )

    first = client.fetch_papers(["ARXIV:2401.00001"])
    second = client.fetch_papers(["ARXIV:2401.00001"])

    assert first == second
    assert first[0].arxiv_id == "2401.00001"
    assert transport.calls == 1
    assert all("test-key" not in url for url in transport.urls)
    assert all(
        "test-key" not in path.name and "test-key" not in path.read_text(encoding="utf-8")
        for path in (tmp_path / "cache").glob("*.json")
    )


def test_client_rejects_missing_key(tmp_path) -> None:
    with pytest.raises(ValueError, match="API key is required"):
        SemanticScholarClient(api_key="", cache=RawResponseCache(tmp_path / "cache"))


def test_all_endpoints_share_the_required_request_spacing(tmp_path) -> None:
    transport = FakeTransport(
        [
            HttpResponse(200, {}, [None]),
            HttpResponse(200, {}, {"data": [], "next": None}),
            HttpResponse(200, {}, {"data": [], "next": None}),
        ]
    )
    clock = FakeClock()
    client = SemanticScholarClient(
        api_key="test-key",
        cache=RawResponseCache(tmp_path / "cache"),
        transport=transport,
        sleep=clock.sleep,
        monotonic=clock.monotonic,
    )

    paper = PaperMetadata(paper_id="paper-1", title="Paper")
    client.fetch_papers(["ARXIV:2401.00001"])
    client.fetch_references(paper)
    client.fetch_citations(paper)

    assert clock.waits == [REQUEST_INTERVAL_SECONDS, REQUEST_INTERVAL_SECONDS]
    assert all(headers["x-api-key"] == "test-key" for headers in transport.headers)


def test_fetch_citations_reports_records_beyond_api_cap(tmp_path) -> None:
    transport = FakeTransport(
        [
            HttpResponse(
                200,
                {},
                {"data": [{"citingPaper": {"paperId": "citing-paper"}}], "next": None},
            )
        ]
    )
    client = SemanticScholarClient(
        api_key="test-key",
        cache=RawResponseCache(tmp_path / "cache"),
        transport=transport,
    )
    paper = PaperMetadata(paper_id="seed", title="Seed", citation_count=10_000, reference_count=0)

    result = client.fetch_citations(paper)

    assert result.paper_ids == ["citing-paper"]
    assert result.missing_count == 9_999


def test_retries_after_429_using_retry_after_header(tmp_path) -> None:
    transport = FakeTransport(
        [
            HttpResponse(429, {"Retry-After": "3"}, {}),
            HttpResponse(200, {}, [None]),
        ]
    )
    clock = FakeClock()
    client = SemanticScholarClient(
        api_key="test-key",
        cache=RawResponseCache(tmp_path / "cache"),
        transport=transport,
        sleep=clock.sleep,
        monotonic=clock.monotonic,
    )

    assert client.fetch_papers(["ARXIV:2401.00001"]) == []
    assert transport.calls == 2
    assert clock.waits == [3.0]


def test_retry_request_is_also_spaced_after_short_retry_after(tmp_path) -> None:
    transport = FakeTransport(
        [
            HttpResponse(429, {"Retry-After": "0"}, {}),
            HttpResponse(200, {}, [None]),
        ]
    )
    clock = FakeClock()
    client = SemanticScholarClient(
        api_key="test-key",
        cache=RawResponseCache(tmp_path / "cache"),
        transport=transport,
        sleep=clock.sleep,
        monotonic=clock.monotonic,
    )

    assert client.fetch_papers(["ARXIV:2401.00001"]) == []

    assert clock.waits == [0.0, REQUEST_INTERVAL_SECONDS]


def test_exponential_backoff_is_capped() -> None:
    assert _retry_delay({}, attempt=10) == MAX_RETRY_DELAY_SECONDS


def test_rerun_reuses_successful_batch_cached_before_rate_limit_stop(tmp_path) -> None:
    first_batch = [{"paperId": f"paper-{index}", "title": "Retrieval"} for index in range(500)]
    transport = FakeTransport(
        [
            HttpResponse(200, {}, first_batch),
            HttpResponse(429, {}, {}),
            HttpResponse(429, {}, {}),
            HttpResponse(429, {}, {}),
        ]
    )
    cache = RawResponseCache(tmp_path / "cache")
    paper_ids = [f"ARXIV:2401.{index:05}" for index in range(501)]
    client = SemanticScholarClient(
        api_key="test-key",
        cache=cache,
        transport=transport,
        sleep=lambda seconds: None,
        max_retries=2,
    )

    with pytest.raises(SemanticScholarRateLimitError, match="after 3 attempts"):
        client.fetch_papers(paper_ids)

    assert len(list((tmp_path / "cache").glob("*.json"))) == 1
    transport.responses.append(HttpResponse(200, {}, [{"paperId": "paper-500"}]))
    rerun_client = SemanticScholarClient(
        api_key="test-key",
        cache=cache,
        transport=transport,
        sleep=lambda seconds: None,
        max_retries=2,
    )

    papers = rerun_client.fetch_papers(paper_ids)

    assert len(papers) == 501
    assert transport.calls == 5
    assert len(list((tmp_path / "cache").glob("*.json"))) == 2


@pytest.mark.parametrize(
    "response",
    [
        HttpResponse(503, {}, {}),
        HttpResponse(200, {}, [{"paperId": "only-one"}]),
    ],
)
def test_error_or_incomplete_batch_response_is_not_cached(tmp_path, response) -> None:
    cache = RawResponseCache(tmp_path / "cache")
    client = SemanticScholarClient(
        api_key="test-key",
        cache=cache,
        transport=FakeTransport([response]),
        sleep=lambda seconds: None,
    )

    with pytest.raises(SemanticScholarError):
        client.fetch_papers(["ARXIV:2401.00001", "ARXIV:2401.00002"])

    assert list((tmp_path / "cache").glob("*.json")) == []


@pytest.mark.parametrize(
    "response",
    [
        HttpResponse(200, {}, {"error": "unavailable"}),
        HttpResponse(200, {}, {"data": "incomplete", "next": None}),
    ],
)
def test_error_or_incomplete_link_response_is_not_cached(tmp_path, response) -> None:
    client = SemanticScholarClient(
        api_key="test-key",
        cache=RawResponseCache(tmp_path / "cache"),
        transport=FakeTransport([response]),
        sleep=lambda seconds: None,
    )

    with pytest.raises(SemanticScholarError):
        client.fetch_references(PaperMetadata(paper_id="paper-1", title="Paper"))

    assert list((tmp_path / "cache").glob("*.json")) == []


def test_reference_with_unresolved_paper_id_is_skipped_and_cached(tmp_path) -> None:
    transport = FakeTransport(
        [HttpResponse(200, {}, {"data": [{"citedPaper": {"paperId": None}}], "next": None})]
    )
    client = SemanticScholarClient(
        api_key="test-key",
        cache=RawResponseCache(tmp_path / "cache"),
        transport=transport,
        sleep=lambda seconds: None,
    )

    result = client.fetch_references(
        PaperMetadata(paper_id="paper-1", title="Paper", reference_count=1)
    )

    assert result.paper_ids == []
    assert result.missing_count == 1
    assert not result.paging_truncated
    assert transport.calls == 1
    assert len(list((tmp_path / "cache").glob("*.json"))) == 1


def test_reference_pagination_reports_when_result_cap_stops_a_next_page(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(semantic_scholar, "MAX_LINK_PAGE_SIZE", 2)
    monkeypatch.setattr(semantic_scholar, "MAX_CITATION_RESULTS", 3)
    transport = FakeTransport(
        [
            HttpResponse(
                200,
                {},
                {
                    "data": [
                        {"citedPaper": {"paperId": "reference-1"}},
                        {"citedPaper": {"paperId": "reference-2"}},
                    ],
                    "next": 2,
                },
            ),
            HttpResponse(
                200,
                {},
                {"data": [{"citedPaper": {"paperId": "reference-3"}}], "next": 3},
            ),
        ]
    )
    client = SemanticScholarClient(
        api_key="test-key",
        cache=RawResponseCache(tmp_path / "cache"),
        transport=transport,
        sleep=lambda seconds: None,
    )

    result = client.fetch_references(
        PaperMetadata(paper_id="paper-1", title="Paper", reference_count=5)
    )

    assert result.paper_ids == ["reference-1", "reference-2", "reference-3"]
    assert result.missing_count == 2
    assert result.paging_truncated
    assert transport.calls == 2


def test_transport_keeps_key_in_header_and_refuses_cross_host_redirects(monkeypatch) -> None:
    captured: dict[str, object] = {}

    class FakeResponse:
        status = 200
        headers = {}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self) -> bytes:
            return b"[]"

    class FakeOpener:
        def open(self, request, timeout):
            captured["request"] = request
            captured["timeout"] = timeout
            return FakeResponse()

    def fake_build_opener(handler_class):
        captured["handler"] = handler_class
        return FakeOpener()

    monkeypatch.setattr(semantic_scholar, "build_opener", fake_build_opener)

    response = _urlopen_transport(
        "GET",
        "https://api.semanticscholar.org/graph/v1/paper/batch",
        {"Accept": "application/json", "x-api-key": "fake-key"},
        None,
    )
    request = captured["request"]
    handler = captured["handler"]()

    assert response.status_code == 200
    assert request.full_url == "https://api.semanticscholar.org/graph/v1/paper/batch"
    assert request.headers == {"Accept": "application/json", "x-api-key": "fake-key"}
    assert captured["handler"] is _NoRedirectHandler
    assert handler.redirect_request(None, None, 302, "Found", {}, "https://example.org/") is None


def test_transport_rejects_non_semantic_scholar_hosts() -> None:
    with pytest.raises(SemanticScholarError, match="outside the Semantic Scholar API host"):
        _urlopen_transport(
            "GET",
            "https://example.org/graph/v1/paper/batch",
            {"x-api-key": "fake-key"},
            None,
        )
