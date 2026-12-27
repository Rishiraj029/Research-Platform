# F02: Paper collector

Status: IMPLEMENTED; live API verification pending | Date: 2026-12-27 | Branch: `feat/F02-collector` | Commit: see git history

## 1. The problem

PaperGraph needs a small, connected set of scientific papers for later parsing, search, and graph work. Choosing papers randomly would make the citation graph less useful. F02 starts from 18 approved arXiv papers and builds a focused, repeatable corpus.

## 2. What it does, and what it does NOT do

- **Does:** expands one citation hop from the seeds, filters and ranks candidates, saves selected metadata and internal citations, and downloads missing PDFs.
- **Does:** caches raw Semantic Scholar responses, reports incomplete link lists, and prints a reviewable dry-run summary.
- **Does not:** make LLM calls, parse PDFs, or build the knowledge graph. Those are later features.
- **Does not:** keep a paper outside the fixed seed set unless it has an arXiv ID, a non-empty abstract, a year from 2020 through 2026, and a retrieval topic signal.

## 3. Concepts used

| Concept or tool | Simple explanation | Why we need it here |
|-----------------|--------------------|---------------------|
| One-hop citation | A paper directly cites, or is cited by, a seed paper. | Finds connected candidates without a costly multi-hop crawl. |
| Cache | A local copy of an API response. | Reuses fetched data on reruns and after filter changes. |
| Pagination | Asking an API for a long list in smaller pages. | Retrieves citation/reference lists while respecting the API cap. |
| Internal citation | A citation where both papers are selected. | Keeps graph links inside the saved corpus. |
| JSONL | One JSON object per line. | Stores growing paper and citation lists in simple text files. |

## 4. How it works (data flow)

```text
18 arXiv seeds -> Semantic Scholar links and metadata -> filter and rank candidates
               -> reserve all seeds, fill remaining limit -> fetch selected references
               -> save internal citation pairs and metadata -> download missing PDFs
```

The default limit is 500 papers total, including the 18 seeds; the minimum is 18. Candidates are ranked by distinct connected seeds, then Semantic Scholar citation count, then case-insensitive title and paper ID. Topic matching uses the stem `retriev`, approved phrases such as `GraphRAG`, `graph RAG`, `vector search`, `semantic search`, and `grounded generation`, plus case-sensitive `RAG` as a whole word. All fixed seeds are reserved before candidate ranking.

Semantic Scholar responses are cached under `backend/data/cache/`. A normal run writes `papers.jsonl`, `citation_pairs.jsonl`, and PDFs under `backend/data/`. These paths are ignored by Git. A dry run still makes API requests and may write cache entries, but does not write corpus files or download PDFs. The API key is optional: without one, the CLI prints `Running without API key: slower and may hit rate limits.` and waits five seconds between uncached requests by default; with a key, it waits one second. `SEMANTIC_SCHOLAR_REQUEST_DELAY_SECONDS` can override either delay. Public access can still be throttled, so no-key mode does not guarantee a successful live run.

The CLI keeps all 18 seeds first in the selection list, followed by ranked candidates. Therefore, the dry-run heading `Top selected papers` means the first 30 in selection order, not the 30 highest-ranked papers overall: the list starts with the seeds. `Lowest selected papers` means the last 30 in selection order. If 30 or fewer papers are selected, those two lists are identical.

## 5. Files

| File | Its one job |
|------|-------------|
| [`../../app/ingest/collect.py`](../../app/ingest/collect.py) | Parse flags and connect settings, clients, runner, and storage. |
| [`../../app/ingest/collector.py`](../../app/ingest/collector.py) | Expand seeds, filter/rank candidates, and collect internal citations. |
| [`../../app/ingest/semantic_scholar.py`](../../app/ingest/semantic_scholar.py) | Make paced, cached API requests and report incomplete link lists. |
| [`../../app/ingest/cache.py`](../../app/ingest/cache.py) | Save raw API responses by request hash. |
| [`../../app/ingest/arxiv.py`](../../app/ingest/arxiv.py) | Download PDFs sequentially and skip files already present. |
| [`../../app/ingest/runner.py`](../../app/ingest/runner.py) | Coordinate dry and real runs and print summaries. |
| [`../../app/ingest/storage.py`](../../app/ingest/storage.py) | Replace generated JSONL metadata and citation files. |
| [`../../app/ingest/models.py`](../../app/ingest/models.py) | Validate paper, link, result, and option data. |
| [`../../app/config.py`](../../app/config.py) | Read the optional API key and request-delay override from settings. |

## 6. Important functions and classes

| Name | Takes in | Gives back | Job |
|------|----------|------------|-----|
| `collect_one_hop` | API source and total limit | `SelectionResult` | Fetches seeds and their one-hop neighbours, then reserves the seeds. |
| `rank_eligible_papers` | papers, seed connections, limit, reserved IDs | ranked `CandidateScore` list | Keeps reserved papers first and fills remaining slots with eligible candidates. |
| `collect_internal_citations` | source and selected papers | `InternalCitationResult` | Fetches references, keeps only selected-to-selected links, and tracks truncated lists. |
| `SemanticScholarClient` | key, cache, optional transport | paper/link data | Paces requests, retries rate limits, and reuses cached responses. |
| `ArxivPdfDownloader` | PDF directory and optional transport | download result | Skips existing PDFs and reports download failures. |
| `run_collection` | clients, options, output stream | printed summary | Avoids corpus writes and downloads in dry-run mode. |

## 7. Why this approach

| Option | Why we chose it, or why not |
|--------|-----------------------------|
| Chosen: fixed seeds, one-hop expansion, deterministic ranking | Keeps the corpus focused and makes selection explainable. |
| Other: two-hop expansion or random papers | More API work and less direct connection to the approved topic. |

## 8. How it connects to PaperGraph

F02 is an offline ingestion step. F03 will parse the PDFs; later features will use the paper metadata and citation links for retrieval and graph construction. The collector writes only under `backend/data/`, which is excluded from Git.

## 9. Run and test it yourself

The help command was run without network access. Automated tests use fakes. The live API was not run by the implementation agent. The developer later attempted no-key dry runs, but they stopped after repeated HTTP 429 responses on seed citation and `/paper/batch` requests; no complete preview or corpus collection has been confirmed.

| # | Command | What it does | Success looks like | If it fails, check |
|---|---------|--------------|--------------------|--------------------|
| 1 | `Set-Location .\backend; uv run python -m app.ingest.collect --help` | Shows the CLI flags without starting collection. | Help lists `--limit`, `--dry-run`, and `--clear-cache`. | Run from the repository root and check that `uv` is installed. If already in `backend`, omit `Set-Location`. |

### Live commands for PowerShell (not run here)

From the repository root in PowerShell; an API key is optional but recommended if anonymous calls are repeatedly rate-limited:

```powershell
Set-Location .\backend
uv run python -m app.ingest.collect --limit 20 --dry-run
uv run python -m app.ingest.collect --limit 20
```

The dry run makes API requests and writes only cache files. The `--limit 20` run also writes selected metadata and internal links and downloads PDFs for the selected papers. A key is not required; if one is available, put it in the repository-root `.env` or the environment. If already in `backend`, do not run `Set-Location .\backend` again.

Automated checks run: `uv run pytest` (**28 passed**) and `uv run ruff check .` (**All checks passed**). Tests cover caching, fake API requests/retries, no-key behavior and pacing, cache resume after rate-limit stops, settings, filtering and ranking, seed reservation, truncated-list warnings, dry-run reports, internal-link summaries, PDF skipping, duplicate-free JSONL replacement, and CLI exit codes (`0` on success, `1` on exhausted rate limits). Pytest also reports an existing Starlette deprecation warning: `httpx` use with `starlette.testclient` is deprecated; the warning recommends `httpx2`.

Live collection has not completed. Recent no-key attempts stopped after six total tries on repeated 429 responses; the successful responses from earlier requests remain cached. Without an API key, the client waits five seconds between requests by default (or uses the configured delay). On 429, it honors `Retry-After`; otherwise it uses exponential waits capped at 60 seconds. After five retries it exits with code `1`, leaves successful responses in the cache, and says to re-run to continue. Retry later without `--clear-cache`, or configure an API key when available.

The CLI returns exit code `0` when collection completes and `1` when rate-limit retries are exhausted. A non-zero code lets PowerShell scripts and automation detect that the run did not finish.

## 10. Common errors and how to debug them

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| The no-key startup warning appears | The collector is using public access and slower pacing. | This is informational; public requests may still be throttled. A key can improve the available rate. |
| Collector stops after repeated 429 responses | Semantic Scholar is throttling the client. | Successful responses remain cached; wait and re-run without `--clear-cache`. |
| A seed cannot be resolved | Semantic Scholar did not return its metadata. | Check API availability and the seed ID, then retry without clearing the cache. Clear it only when intentionally refetching responses. |
| A warning says links were not fetched | The API link-list cap was reached. | Treat the result as incomplete; the collector reports the number missing rather than hiding truncation. |

## 11. Limits and known issues

- Semantic Scholar requests are paced at five seconds without a key and one second with a key by default; arXiv PDF requests are paced at one per three seconds.
- After five retries for a request, rate-limit exhaustion stops the run; `Retry-After` is honored, otherwise exponential backoff is capped at 60 seconds.
- Link pages contain at most 1,000 records, and the collector caps each link relation at 9,999 records. It warns when the API's reported count exceeds the fetched unique IDs.
- `--limit` controls the selected corpus size, not how many seed citation pages must be fetched. A small limit still expands all 18 seeds.
- The live API workflow has not completed: the developer's no-key dry-run attempts were rate-limited. Automated tests use fakes, so they do not prove live API availability.
- Dry-run performs real API requests, but writes only to the cache. A non-dry run also writes JSONL files and downloads PDFs.
- Every fixed seed is retained; the candidate eligibility filter is applied to non-seed candidates.

## 12. Be able to explain without AI

- [ ] Explain why the 18 seeds are reserved before candidate ranking.
- [ ] Explain how a candidate's seed-connection count is calculated.
- [ ] Explain what dry-run writes and what it does not write.
- [ ] Explain why citation pairs are saved only when both papers are selected.

## 13. Interview preparation

**How I would describe it to a recruiter (3-4 sentences):**

I built a repeatable paper-collection script for a research RAG project. It expands from a fixed set of seed papers, filters candidates by year and retrieval topic, and ranks them by seed connections and citation count. It caches API responses, reports truncated citation lists, saves internal citation links, and skips PDFs already downloaded.

**Questions and answers (5-8, based on this real code):**

1. Q: Why reserve seeds before ranking?
   A: They are the approved starting corpus and must remain in the result even when many candidates rank higher.
2. Q: How does the collector avoid duplicate API requests on reruns?
   A: `RawResponseCache` stores the response under a hash of the request description.
3. Q: What does a dry run do?
   A: It fetches, filters, ranks, and prints the review summary. It may write API cache entries but does not write corpus files or download PDFs.
4. Q: How are citation links saved?
   A: The collector fetches references for selected papers and retains only pairs whose two paper IDs are both selected.
5. Q: What happens when a link list is too long?
   A: Fetching stops at the configured API cap and a warning reports the uncollected count.
6. Q: What does `--limit 20` select?
   A: Up to 20 papers total: the 18 seeds and up to 2 eligible candidates. It does not limit seed expansion.

**Self-test (3 questions, answers at the very bottom of this file):**
1. Does dry-run avoid all network requests?
2. Does the limit count include the fixed seeds?
3. Which citation links are written?

**Concepts to revise:** citation graph, pagination, JSONL, rate limiting, cache.

## 14. New words

| Word | Meaning |
|------|---------|
| Candidate | A paper found through a seed's citations or references. |
| Idempotent | Safe to rerun without appending duplicate output; JSONL files are replaced and existing PDFs are skipped. |
| Rate limit | A maximum pace for requests to a service. |

---
Self-test answers:
1. No. Dry-run still fetches from Semantic Scholar; it writes only to the API cache.
2. Yes. The default 500 and `--limit 20` include the seeds.
3. Only directed citation pairs where both paper IDs are selected.
