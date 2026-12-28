"""Orchestrate collection without putting business logic in the CLI parser."""

from collections.abc import Callable, Sequence
from typing import TextIO

from app.ingest.arxiv import ArxivPdfDownloader
from app.ingest.collector import (
    SEED_ARXIV_IDS,
    PaperSource,
    collect_internal_citations,
    collect_one_hop,
    most_connected_papers,
    rank_candidates,
    seed_connection_histogram,
    selected_papers_by_year,
)
from app.ingest.models import (
    CandidateScore,
    CollectorOptions,
    InternalCitationResult,
    SelectionResult,
)

SelectionFunction = Callable[[PaperSource, int], SelectionResult]
InternalCitationFunction = Callable[[PaperSource, Sequence], InternalCitationResult]
WriteFunction = Callable[..., None]


def run_collection(
    *,
    source: PaperSource,
    downloader: ArxivPdfDownloader,
    options: CollectorOptions,
    write_collection: WriteFunction,
    output: TextIO,
    select: SelectionFunction = collect_one_hop,
    collect_internal: InternalCitationFunction = collect_internal_citations,
) -> None:
    """Collect and print a reviewable summary; dry runs intentionally do not write corpus data."""
    selection = select(source, options.limit)
    _print_selection_summary(selection, output)
    if options.dry_run:
        print("Dry run: no metadata, citation pairs, or PDFs were written.", file=output)
        return

    internal = collect_internal(source, selection.selected)
    write_collection(selected=selection.selected, citation_pairs=internal.pairs)
    downloads = [downloader.download(candidate.paper) for candidate in selection.selected]
    failed_downloads = [download for download in downloads if download.status == "failed"]
    _print_real_run_summary(selection, internal, failed_downloads, output)


def _print_selection_summary(selection: SelectionResult, output: TextIO) -> None:
    selected = selection.selected
    print(f"Selected papers: {len(selected)}", file=output)
    print(f"Seed-connection histogram: {seed_connection_histogram(selected)}", file=output)
    print(f"Selected papers by year: {selected_papers_by_year(selected)}", file=output)
    for warning in selection.citation_warnings:
        print(
            f"WARNING: seed citation list cut off for {warning.title} "
            f"({warning.paper_id}); {warning.missing_count} citations were not fetched.",
            file=output,
        )
    ranked = list(enumerate(rank_candidates(selected), start=1))
    ranked_non_seeds = [
        (rank, candidate)
        for rank, candidate in ranked
        if candidate.paper.arxiv_id not in SEED_ARXIV_IDS
    ]
    _print_candidates("Top selected papers", ranked[:30], output)
    _print_candidates("Lowest selected papers", ranked_non_seeds[-30:], output)


def _print_candidates(
    title: str, ranked_candidates: Sequence[tuple[int, CandidateScore]], output: TextIO
) -> None:
    print(title + ":", file=output)
    for rank, candidate in ranked_candidates:
        paper = candidate.paper
        print(
            f"- Rank {rank} | {paper.title} | {paper.year} | "
            f"seed connections: {candidate.seed_connection_count}",
            file=output,
        )


def _print_real_run_summary(
    selection: SelectionResult,
    internal: InternalCitationResult,
    failed_downloads,
    output: TextIO,
) -> None:
    papers_with_no_links = len(selection.selected) - internal.papers_with_links
    print(f"Citation links: {len(internal.pairs)}", file=output)
    print(f"Papers with internal links: {internal.papers_with_links}", file=output)
    print(f"Papers with no links to others: {papers_with_no_links}", file=output)
    print(f"Failed downloads: {len(failed_downloads)}", file=output)
    papers_by_id = {candidate.paper.paper_id: candidate.paper for candidate in selection.selected}
    for download in failed_downloads:
        paper = papers_by_id[download.paper_id]
        arxiv_id = " ".join((download.arxiv_id or "N/A").split())
        title = " ".join(paper.title.split())
        reason = " ".join((download.detail or "No failure reason provided.").split())
        print(
            f"- ID: {arxiv_id} | Title: {title} | Reason: {reason}",
            file=output,
        )
    affected_label = "paper" if internal.papers_with_missing_records == 1 else "papers"
    print(
        f"References: {internal.references_with_records} of "
        f"{internal.reported_reference_count} have Semantic Scholar records; "
        f"{internal.papers_with_missing_records} {affected_label} affected "
        "(complete reference lists).",
        file=output,
    )
    for warning in internal.reference_warnings:
        if warning.missing_count:
            message = (
                f"WARNING: reference list cut off for {warning.title} "
                f"({warning.paper_id}); {warning.missing_count} references were not fetched."
            )
        else:
            message = (
                f"WARNING: reference pagination cut off for {warning.title} "
                f"({warning.paper_id}); more references may be available beyond the result cap."
            )
        print(message, file=output)
    print("10 papers with the most internal citation links:", file=output)
    for candidate, link_count in most_connected_papers(selection.selected, internal.pairs):
        print(f"- {candidate.paper.title} | internal links: {link_count}", file=output)
