"""Resumable, single-connection PDF downloads from arXiv."""

import time
from collections.abc import Callable
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.ingest.models import PaperMetadata, PdfDownloadResult

PdfTransport = Callable[[str], bytes]


class ArxivPdfDownloader:
    """Download PDFs at the arXiv API's required one-request-per-three-seconds pace."""

    def __init__(
        self,
        *,
        pdf_directory: Path,
        transport: PdfTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        monotonic: Callable[[], float] = time.monotonic,
        request_delay_seconds: float = 3.0,
    ) -> None:
        self._pdf_directory = pdf_directory
        self._transport = transport or _download_pdf
        self._sleep = sleep
        self._monotonic = monotonic
        self._request_delay_seconds = request_delay_seconds
        self._last_request_at: float | None = None

    def download(self, paper: PaperMetadata) -> PdfDownloadResult:
        if not paper.arxiv_id:
            return PdfDownloadResult(
                paper_id=paper.paper_id,
                arxiv_id="",
                status="failed",
                detail="Paper has no arXiv ID.",
            )

        destination = self._pdf_path(paper.arxiv_id)
        if destination.exists():
            return PdfDownloadResult(
                paper_id=paper.paper_id,
                arxiv_id=paper.arxiv_id,
                status="skipped",
            )

        try:
            self._wait_for_rate_limit()
            pdf_bytes = self._transport(f"https://arxiv.org/pdf/{paper.arxiv_id}")
            self._pdf_directory.mkdir(parents=True, exist_ok=True)
            temporary_path = destination.with_suffix(".partial")
            temporary_path.write_bytes(pdf_bytes)
            temporary_path.replace(destination)
        except (HTTPError, OSError, URLError) as error:
            return PdfDownloadResult(
                paper_id=paper.paper_id,
                arxiv_id=paper.arxiv_id,
                status="failed",
                detail=str(error),
            )

        return PdfDownloadResult(
            paper_id=paper.paper_id,
            arxiv_id=paper.arxiv_id,
            status="downloaded",
        )

    def _pdf_path(self, arxiv_id: str) -> Path:
        return self._pdf_directory / f"{arxiv_id.replace('/', '_')}.pdf"

    def _wait_for_rate_limit(self) -> None:
        now = self._monotonic()
        if self._last_request_at is not None:
            wait_seconds = self._request_delay_seconds - (now - self._last_request_at)
            if wait_seconds > 0:
                self._sleep(wait_seconds)
        self._last_request_at = self._monotonic()


def _download_pdf(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "PaperGraph research collector"})
    with urlopen(request, timeout=60) as response:  # noqa: S310 - URL comes from a verified arXiv ID.
        return response.read()
