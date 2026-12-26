import pytest

from app.ingest.cache import RawResponseCache
from app.ingest.models import PaperMetadata
from app.ingest.semantic_scholar import (
    MAX_RETRY_DELAY_SECONDS,
    HttpResponse,
    SemanticScholarClient,
    SemanticScholarRateLimitError,
    _retry_delay,
)


class FakeTransport:
    def __init__(self, responses: list[HttpResponse]) -> None:
        self.responses = responses
        self.calls = 0
        self.headers: list[dict[str, str]] = []

    def __call__(self, method, url, headers, body) -> HttpResponse:
        del method, url, body
        self.headers.append(headers)
        response = self.responses[self.calls]
        self.calls += 1
        return response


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
    client = SemanticScholarClient(
        api_key="test-key",
        cache=RawResponseCache(tmp_path / "cache"),
        transport=transport,
        request_delay_seconds=0,
    )

    first = client.fetch_papers(["ARXIV:2401.00001"])
    second = client.fetch_papers(["ARXIV:2401.00001"])

    assert first == second
    assert first[0].arxiv_id == "2401.00001"
    assert transport.calls == 1


def test_client_without_key_omits_key_header_and_waits_five_seconds(tmp_path) -> None:
    transport = FakeTransport([HttpResponse(200, {}, []), HttpResponse(200, {}, [])])
    waits: list[float] = []
    client = SemanticScholarClient(
        api_key=None,
        cache=RawResponseCache(tmp_path / "cache"),
        transport=transport,
        sleep=waits.append,
        monotonic=lambda: 0.0,
    )

    client.fetch_papers(["ARXIV:2401.00001"])
    client.fetch_papers(["ARXIV:2401.00002"])

    assert all("x-api-key" not in headers for headers in transport.headers)
    assert waits == [5.0]


def test_authenticated_client_waits_one_second_by_default(tmp_path) -> None:
    transport = FakeTransport([HttpResponse(200, {}, []), HttpResponse(200, {}, [])])
    waits: list[float] = []
    client = SemanticScholarClient(
        api_key="test-key",
        cache=RawResponseCache(tmp_path / "cache"),
        transport=transport,
        sleep=waits.append,
        monotonic=lambda: 0.0,
    )

    client.fetch_papers(["ARXIV:2401.00001"])
    client.fetch_papers(["ARXIV:2401.00002"])

    assert waits == [1.0]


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
        request_delay_seconds=0,
    )
    paper = PaperMetadata(paper_id="seed", title="Seed", citation_count=10_000, reference_count=0)

    result = client.fetch_citations(paper)

    assert result.paper_ids == ["citing-paper"]
    assert result.missing_count == 9_999


def test_retries_after_429_using_retry_after_header(tmp_path) -> None:
    transport = FakeTransport(
        [
            HttpResponse(429, {"Retry-After": "3"}, {}),
            HttpResponse(200, {}, []),
        ]
    )
    waits: list[float] = []
    client = SemanticScholarClient(
        api_key="test-key",
        cache=RawResponseCache(tmp_path / "cache"),
        transport=transport,
        sleep=waits.append,
        request_delay_seconds=0,
    )

    assert client.fetch_papers(["ARXIV:2401.00001"]) == []
    assert transport.calls == 2
    assert waits == [3.0]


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
        api_key=None,
        cache=cache,
        transport=transport,
        sleep=lambda seconds: None,
        request_delay_seconds=0,
        max_retries=2,
    )

    with pytest.raises(SemanticScholarRateLimitError, match="after 3 attempts"):
        client.fetch_papers(paper_ids)

    assert len(list((tmp_path / "cache").glob("*.json"))) == 1
    transport.responses.append(HttpResponse(200, {}, [{"paperId": "paper-500"}]))
    rerun_client = SemanticScholarClient(
        api_key=None,
        cache=cache,
        transport=transport,
        sleep=lambda seconds: None,
        request_delay_seconds=0,
        max_retries=2,
    )

    papers = rerun_client.fetch_papers(paper_ids)

    assert len(papers) == 501
    assert transport.calls == 5
    assert len(list((tmp_path / "cache").glob("*.json"))) == 2
