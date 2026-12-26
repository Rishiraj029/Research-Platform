"""Small, rate-limited client for the Semantic Scholar Graph API."""

import json
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from app.ingest.cache import RawResponseCache
from app.ingest.models import LinkedPaperIds, PaperMetadata

BASE_URL = "https://api.semanticscholar.org/graph/v1"
MAX_BATCH_IDS = 500
MAX_LINK_PAGE_SIZE = 1_000
MAX_CITATION_RESULTS = 9_999
MAX_RETRY_DELAY_SECONDS = 60.0
PAPER_FIELDS = (
    "paperId,title,abstract,year,publicationDate,authors,venue,externalIds,"
    "citationCount,referenceCount,openAccessPdf"
)


@dataclass(frozen=True)
class HttpResponse:
    status_code: int
    headers: dict[str, str]
    payload: dict[str, Any] | list[Any]


Transport = Callable[[str, str, dict[str, str], bytes | None], HttpResponse]


class SemanticScholarError(RuntimeError):
    """The API did not return a usable response after retries."""


class SemanticScholarRateLimitError(SemanticScholarError):
    """The API continued rate-limiting after all retries."""


class SemanticScholarClient:
    """Fetch paper data with paced requests and retry handling."""

    def __init__(
        self,
        *,
        api_key: str | None,
        cache: RawResponseCache,
        transport: Transport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        monotonic: Callable[[], float] = time.monotonic,
        request_delay_seconds: float | None = None,
        max_retries: int = 5,
    ) -> None:
        self._api_key = api_key
        self._cache = cache
        self._transport = transport or _urlopen_transport
        self._sleep = sleep
        self._monotonic = monotonic
        self._request_delay_seconds = (
            request_delay_seconds
            if request_delay_seconds is not None
            else (1.0 if api_key else 5.0)
        )
        self._max_retries = max_retries
        self._last_request_at: float | None = None

    def fetch_papers(self, paper_ids: Sequence[str]) -> list[PaperMetadata]:
        papers: list[PaperMetadata] = []
        for start in range(0, len(paper_ids), MAX_BATCH_IDS):
            batch_ids = list(paper_ids[start : start + MAX_BATCH_IDS])
            payload = self._request_json(
                method="POST",
                path="/paper/batch",
                params={"fields": PAPER_FIELDS},
                body={"ids": batch_ids},
            )
            if not isinstance(payload, list):
                raise SemanticScholarError("Paper batch response was not a list.")
            papers.extend(_paper_from_api(item) for item in payload if item is not None)
        return papers

    def fetch_references(self, paper: PaperMetadata) -> LinkedPaperIds:
        return self._fetch_linked_paper_ids(
            paper_id=paper.paper_id,
            relation="references",
            nested_paper_key="citedPaper",
            expected_count=paper.reference_count,
            result_cap=MAX_CITATION_RESULTS,
        )

    def fetch_citations(self, paper: PaperMetadata) -> LinkedPaperIds:
        return self._fetch_linked_paper_ids(
            paper_id=paper.paper_id,
            relation="citations",
            nested_paper_key="citingPaper",
            expected_count=paper.citation_count,
            result_cap=MAX_CITATION_RESULTS,
        )

    def _fetch_linked_paper_ids(
        self,
        *,
        paper_id: str,
        relation: str,
        nested_paper_key: str,
        expected_count: int,
        result_cap: int,
    ) -> LinkedPaperIds:
        paper_ids: list[str] = []
        offset = 0

        while offset < result_cap:
            limit = min(MAX_LINK_PAGE_SIZE, result_cap - offset)
            payload = self._request_json(
                method="GET",
                path=f"/paper/{paper_id}/{relation}",
                params={"fields": "paperId", "offset": str(offset), "limit": str(limit)},
            )
            if not isinstance(payload, dict):
                raise SemanticScholarError(f"{relation.title()} response was not an object.")

            entries = payload.get("data", [])
            if not isinstance(entries, list):
                raise SemanticScholarError(f"{relation.title()} response data was not a list.")
            for entry in entries:
                linked_paper = entry.get(nested_paper_key, {})
                linked_id = linked_paper.get("paperId")
                if linked_id:
                    paper_ids.append(linked_id)

            next_offset = payload.get("next")
            if next_offset is None:
                break
            offset = int(next_offset)

        unique_ids = list(dict.fromkeys(paper_ids))
        return LinkedPaperIds(
            paper_ids=unique_ids,
            missing_count=max(0, expected_count - len(unique_ids)),
        )

    def _request_json(
        self,
        *,
        method: str,
        path: str,
        params: dict[str, str],
        body: dict[str, Any] | None = None,
    ) -> dict[str, Any] | list[Any]:
        query = urlencode(sorted(params.items()))
        request = f"{method} {path}?{query}"
        if body is not None:
            request = f"{request} {json.dumps(body, sort_keys=True, separators=(',', ':'))}"
        cached = self._cache.get(request)
        if cached is not None:
            return cached

        url = f"{BASE_URL}{path}?{query}"
        request_body = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        if self._api_key:
            headers["x-api-key"] = self._api_key

        for attempt in range(self._max_retries + 1):
            self._wait_for_rate_limit()
            response = self._transport(method, url, headers, request_body)
            if response.status_code != 429:
                if response.status_code >= 400:
                    raise SemanticScholarError(
                        f"Semantic Scholar returned HTTP {response.status_code} for {path}."
                    )
                self._cache.put(request, response.payload)
                return response.payload

            if attempt == self._max_retries:
                break
            self._sleep(_retry_delay(response.headers, attempt))

        raise SemanticScholarRateLimitError(
            f"Semantic Scholar kept rate-limiting {path} after {self._max_retries + 1} attempts."
        )

    def _wait_for_rate_limit(self) -> None:
        now = self._monotonic()
        if self._last_request_at is not None:
            wait_seconds = self._request_delay_seconds - (now - self._last_request_at)
            if wait_seconds > 0:
                self._sleep(wait_seconds)
        self._last_request_at = self._monotonic()


def _paper_from_api(item: dict[str, Any]) -> PaperMetadata:
    external_ids = item.get("externalIds") or {}
    return PaperMetadata(
        paper_id=item["paperId"],
        title=item.get("title") or "",
        abstract=item.get("abstract"),
        year=item.get("year"),
        arxiv_id=external_ids.get("ArXiv"),
        citation_count=item.get("citationCount") or 0,
        reference_count=item.get("referenceCount") or 0,
    )


def _retry_delay(headers: dict[str, str], attempt: int) -> float:
    retry_after = next(
        (value for key, value in headers.items() if key.lower() == "retry-after"),
        None,
    )
    if retry_after is not None:
        try:
            return max(0.0, float(retry_after))
        except ValueError:
            try:
                retry_at = parsedate_to_datetime(retry_after)
            except (TypeError, ValueError, OverflowError):
                retry_at = None
            if retry_at is not None:
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=UTC)
                return max(0.0, (retry_at - datetime.now(UTC)).total_seconds())
    return min(float(2**attempt), MAX_RETRY_DELAY_SECONDS)


def _urlopen_transport(
    method: str, url: str, headers: dict[str, str], body: bytes | None
) -> HttpResponse:
    request = Request(url, data=body, headers=headers, method=method)
    try:
        with urlopen(request, timeout=30) as response:  # noqa: S310 - URL is a fixed API base URL.
            return HttpResponse(
                status_code=response.status,
                headers=dict(response.headers.items()),
                payload=json.loads(response.read().decode("utf-8")),
            )
    except HTTPError as error:
        payload: dict[str, Any] | list[Any] = {}
        if error.fp is not None:
            try:
                payload = json.loads(error.read().decode("utf-8"))
            except json.JSONDecodeError:
                pass
        return HttpResponse(
            status_code=error.code,
            headers=dict(error.headers.items()),
            payload=payload,
        )
