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
    arguments = parser.parse_args()
    options = CollectorOptions(
        limit=arguments.limit, dry_run=arguments.dry_run
    )
    settings = Settings()
    if not settings.semantic_scholar_api_key:
        print(
            "Semantic Scholar API key is required. Set SEMANTIC_SCHOLAR_API_KEY in the "
            "repository-root .env file; see .env.example.",
            file=sys.stderr,
        )
        return 1

    cache = RawResponseCache(DATA_DIRECTORY / "cache")

    source = SemanticScholarClient(
        api_key=settings.semantic_scholar_api_key,
        cache=cache,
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
