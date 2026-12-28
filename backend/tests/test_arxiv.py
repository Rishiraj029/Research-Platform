from app.ingest.arxiv import ArxivPdfDownloader
from app.ingest.models import PaperMetadata


def paper() -> PaperMetadata:
    return PaperMetadata(
        paper_id="paper-1",
        title="Retrieval paper",
        abstract="Uses retrieval.",
        year=2024,
        arxiv_id="2401.00001",
    )


def test_download_skips_existing_pdf_without_making_another_request(tmp_path) -> None:
    urls: list[str] = []

    def transport(url: str) -> bytes:
        urls.append(url)
        return b"%PDF-test"

    downloader = ArxivPdfDownloader(
        pdf_directory=tmp_path / "pdfs", transport=transport, request_delay_seconds=0
    )

    first = downloader.download(paper())
    second = downloader.download(paper())

    assert first.status == "downloaded"
    assert second.status == "skipped"
    assert urls == ["https://arxiv.org/pdf/2401.00001"]
    assert (tmp_path / "pdfs" / "2401.00001.pdf").read_bytes() == b"%PDF-test"


def test_download_reports_network_failure_without_creating_pdf(tmp_path) -> None:
    def unavailable(url: str) -> bytes:
        raise OSError(f"Could not reach {url}")

    downloader = ArxivPdfDownloader(
        pdf_directory=tmp_path / "pdfs", transport=unavailable, request_delay_seconds=0
    )

    result = downloader.download(paper())

    assert result.status == "failed"
    assert result.detail == "Could not reach https://arxiv.org/pdf/2401.00001"
    assert not (tmp_path / "pdfs" / "2401.00001.pdf").exists()
