"""Run the F02 paper collector from the command line."""

import argparse
import sys
from pathlib import Path

from app.config import Settings
from app.ingest.arxiv import ArxivPdfDownloader
from app.ingest.cache import RawResponseCache
from app.ingest.models import CollectorOptions
from app.ingest.runner import run_collection
from app.ingest.semantic_scholar import (
    SemanticScholarClient,
    SemanticScholarRateLimitError,
)
from app.ingest.storage import write_collection

DATA_DIRECTORY = Path(__file__).resolve().parents[2] / "data"


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect a connected RAG paper corpus.")
    parser.add_argument(
        "--limit", type=int, default=500, help="Maximum selected papers (minimum 18)."
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Fetch and rank, but write only API cache."
    )
    parser.add_argument(
        "--clear-cache",
        action="store_true",
        help="Delete cached raw API responses before collecting.",
    )
    arguments = parser.parse_args()
    options = CollectorOptions(
        limit=arguments.limit, dry_run=arguments.dry_run, clear_cache=arguments.clear_cache
    )
    settings = Settings()
    if not settings.semantic_scholar_api_key:
        print("Running without API key: slower and may hit rate limits.")

    cache = RawResponseCache(DATA_DIRECTORY / "cache")
    if options.clear_cache:
        print(f"Cleared {cache.clear()} cached API responses.")

    source = SemanticScholarClient(
        api_key=settings.semantic_scholar_api_key,
        cache=cache,
        request_delay_seconds=settings.semantic_scholar_request_delay_seconds,
    )
    downloader = ArxivPdfDownloader(pdf_directory=DATA_DIRECTORY / "pdfs")
    try:
        run_collection(
            source=source,
            downloader=downloader,
            options=options,
            write_collection=lambda **kwargs: write_collection(
                data_directory=DATA_DIRECTORY, **kwargs
            ),
            output=sys.stdout,
        )
    except SemanticScholarRateLimitError as error:
        print(
            f"Collection stopped after repeated rate limits ({error}). "
            "Fetched responses remain cached; re-run to continue.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
