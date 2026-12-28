# F02: Paper collector

Status: IMPLEMENTED; live API verification pending | Date: 2026-12-27 | Branch: `feat/F02-collector` | Commit: see git history

## 1. The problem

PaperGraph needs a small, connected set of scientific papers for later parsing, search, and graph work. Choosing papers randomly would make the citation graph less useful. F02 starts from 18 approved arXiv papers and builds a focused, repeatable corpus.

## 2. What it does, and what it does NOT do

- **Does:** expands one citation hop from the seeds, filters and ranks candidates, saves selected metadata and internal citations, and downloads missing PDFs.
- **Does:** caches raw Semantic Scholar responses, distinguishes capped link lists from missing Semantic Scholar records, and prints a reviewable dry-run summary.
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

Semantic Scholar responses are cached under `backend/data/cache/`. Only HTTP 200 responses with a complete, endpoint-appropriate JSON shape are cached. Error responses and invalid or incomplete payloads are not cached. The cache key describes the method, path, query, and request body; it does not include the API key. Cache entries and corpus files are written to a temporary file and then replaced, so a failed write does not leave a half-written final file.

A normal run writes `papers.jsonl`, `citation_pairs.jsonl`, and PDFs under `backend/data/`. Re-running replaces the JSONL files instead of appending duplicates, and skips PDFs already present. A dry run still makes API requests and may write cache entries, but does not write corpus files or download PDFs.

The API key is required. The CLI loads `SEMANTIC_SCHOLAR_API_KEY` from the repository-root `.env`; if it is missing, it stops with exit code `1` before creating clients. The key is sent in the `x-api-key` header only to `api.semanticscholar.org`; redirects are refused so the header cannot be forwarded to another host. Batch, reference, citation, and retry requests are sequential and share at least 1.2 seconds between requests. On HTTP 429, the client honors `Retry-After`; otherwise, it uses exponential backoff capped at 60 seconds. Five retries are allowed before the CLI stops with exit code `1`.

The CLI keeps all 18 seeds in the selected corpus. For its dry-run preview, it sorts every selected paper using the candidate ranking order: distinct seed connections, Semantic Scholar citation count, case-insensitive title, then paper ID. `Top selected papers` shows the first 30 in this order, with their rank and seed-connection count. `Lowest selected papers` shows the last 30 non-seed papers in the same order; fixed seeds are excluded from this list.

Semantic Scholar's `referenceCount` can be greater than the number of returned reference records with a paper ID, even when pagination is complete. The real-run summary reports the number of references with Semantic Scholar records versus the total reported count, and how many papers have a gap. A per-paper “reference list cut off” warning is reserved for pages where the API still reports a `next` offset after the collector reaches its 9,999-record cap. Seed citation cut-off warnings remain per seed.

## 5. Files

| File | Its one job |
|------|-------------|
| [`../../app/ingest/collect.py`](../../app/ingest/collect.py) | Parse flags and connect settings, clients, runner, and storage. |
| [`../../app/ingest/collector.py`](../../app/ingest/collector.py) | Expand seeds, filter/rank candidates, and collect internal citations. |
| [`../../app/ingest/semantic_scholar.py`](../../app/ingest/semantic_scholar.py) | Make paced, cached API requests and report incomplete link lists. |
| [`../../app/ingest/cache.py`](../../app/ingest/cache.py) | Save raw API responses by request hash. |
| [`../../app/ingest/arxiv.py`](../../app/ingest/arxiv.py) | Download PDFs sequentially and skip files already present. |
| [`../../app/ingest/runner.py`](../../app/ingest/runner.py) | Coordinate dry and real runs and print summaries, including each failed PDF's ID, title, and reason. |
| [`../../app/ingest/storage.py`](../../app/ingest/storage.py) | Replace generated JSONL metadata and citation files. |
| [`../../app/ingest/models.py`](../../app/ingest/models.py) | Validate paper, link, result, and option data. |
| [`../../app/config.py`](../../app/config.py) | Read the Semantic Scholar API key from the repository-root environment file. |

## 6. Important functions and classes

| Name | Takes in | Gives back | Job |
|------|----------|------------|-----|
| `collect_one_hop` | API source and total limit | `SelectionResult` | Fetches seeds and their one-hop neighbours, then reserves the seeds. |
| `rank_eligible_papers` | papers, seed connections, limit, reserved IDs | ranked `CandidateScore` list | Keeps reserved papers first and fills remaining slots with eligible candidates. |
| `collect_internal_citations` | source and selected papers | `InternalCitationResult` | Fetches references, keeps only selected-to-selected links, aggregates complete-list record gaps, and tracks capped pagination. |
| `SemanticScholarClient` | required key, cache, optional test transport | paper/link data | Shares request pacing across endpoints and retries, validates responses, and reuses cached successes. |
| `ArxivPdfDownloader` | PDF directory and optional transport | download result | Skips existing PDFs and reports download failures. |
| `run_collection` | clients, options, output stream | printed summary | Avoids corpus writes and downloads in dry-run mode; real-run output lists every failed PDF with its arXiv ID, title, and recorded reason. |

## 7. Why this approach

| Option | Why we chose it, or why not |
|--------|-----------------------------|
| Chosen: fixed seeds, one-hop expansion, deterministic ranking | Keeps the corpus focused and makes selection explainable. |
| Other: two-hop expansion or random papers | More API work and less direct connection to the approved topic. |

## 8. How it connects to PaperGraph

F02 is an offline ingestion step. F03 will parse the PDFs; later features will use the paper metadata and citation links for retrieval and graph construction. The collector writes only under `backend/data/`, which is excluded from Git.

## 9. Data sources and attribution

F02 downloads papers and PDFs from arXiv and uses Semantic Scholar for paper metadata and citation links. Credit both sources in published work. The final report must cite Kinney et al. (2023), ["The Semantic Scholar Open Data Platform"](https://arxiv.org/abs/2301.10140).

## 10. Run and test it yourself

Automated tests use fakes. The cache audit found complete reference pagination for all 20 papers in the saved `--limit 20` run; for example, RAG reported 68 references but returned 67 records with paper IDs, while REALM reported 42 and returned 41 IDs from 42 rows (one row had a null ID). No live API request was made during this update.

| # | Command | What it does | Success looks like | If it fails, check |
|---|---------|--------------|--------------------|--------------------|
| 1 | `Set-Location .\backend; uv run python -m app.ingest.collect --help` | Shows the CLI flags without starting collection. | Help lists `--limit` and `--dry-run`. | Run from the repository root and check that `uv` is installed. If already in `backend`, omit `Set-Location`. |

### Manual verification in PowerShell (run yourself)

From `backend`, after setting `SEMANTIC_SCHOLAR_API_KEY` in the repository-root `.env`:

```powershell
uv run python -m app.ingest.collect --limit 20
uv run python -m app.ingest.collect --limit 20
uv run python -m app.ingest.collect --dry-run
uv run python -m app.ingest.collect
```

Run the `--limit 20` command twice in a row to collect the 18 seeds and up to two candidates, then confirm cached API responses are reused, existing PDFs are skipped, and the paper/citation files still contain unique records. Compare the second run's duration and output-file line counts with the first. Next, run the full dry run: it previews up to 500 papers, including the two histograms, the seed citation cut-off warning, up to 30 top-ranked papers and up to 30 lowest-ranked non-seeds. Review that corpus before the final command. The last command performs the full collection and writes metadata, citation links, and missing PDFs. All these commands use the live API; they were not run during this update.

### Recorded real run: `--limit 20`

The completed normal run reported 20 selected papers, 94 internal citation links, internal links for all 20 papers, and no failed PDF downloads. Its year histogram was `{2020: 4, 2021: 1, 2022: 1, 2023: 4, 2024: 9, 2026: 1}`. This is a skewed sample: 2024 has the largest count, and the selected papers include no 2025 papers. Do not treat this small run as a balanced view of the field.

The run also warned that the seed paper *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks* had 13,804 citations not fetched. Its citation list was truncated at the collector's result cap, so its neighborhood in the collected corpus is incomplete. This is a known collection limitation, not a failed PDF download. These figures describe the recorded `--limit 20` run, not a verified full 500-paper run.

Automated tests use fake clients and transports; they do not call Semantic Scholar or arXiv. Tests cover required-key behavior, header placement and redirect refusal, shared pacing across endpoints and retries, retry handling, cache validation, atomic file replacement, filtering and ranking, seed reservation, pagination-cutoff versus missing-record reporting, dry-run rank output, internal-link summaries, PDF skipping, and duplicate-free JSONL replacement.

No live collection was run during this update. Successful earlier responses remain in the cache. A rate-limit stop returns code `1` and leaves previously cached successful responses available for a rerun; a completed collection returns code `0`.

The CLI also returns code `1` immediately if the required API key is missing. A non-zero code lets PowerShell scripts and automation detect that the run did not finish.

## 11. Common errors and how to debug them

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| The collector says the API key is required | `SEMANTIC_SCHOLAR_API_KEY` is missing from the repository-root `.env` or process environment. | Copy the placeholder from `.env.example` and set the key; do not put it in source code. |
| Collector stops after repeated 429 responses | Semantic Scholar is throttling the client. | Successful responses remain cached; wait and rerun so the collector can reuse them. |
| Summary reports failed PDF downloads | arXiv returned an error, the request could not reach arXiv, or the paper has no arXiv ID. | Read the following failure line for the paper ID, title, and reason. The same run does not retry a failed PDF; a later normal run tries again if the PDF is still missing. |
| A seed cannot be resolved | Semantic Scholar did not return its metadata. | Check API availability and the seed ID, then rerun; cached successful responses are reused. |
| The reference summary reports fewer records than `referenceCount` | Some reported references do not have a returned Semantic Scholar paper ID, even though pagination completed. | The aggregate is informational; it is not a pagination cut-off warning. |
| A reference list is reported as cut off | The API still provided another page after the 9,999-record cap. | Treat that paper's fetched reference list as incomplete. |

## 12. Limits and known issues

- All Semantic Scholar endpoints and retries are paced at least 1.2 seconds apart; arXiv PDF requests are paced at one per three seconds.
- After five retries for a request, rate-limit exhaustion stops the run; `Retry-After` is honored, otherwise exponential backoff is capped at 60 seconds.
- Link pages contain at most 1,000 records, and the collector caps each link relation at 9,999 records. It aggregates missing Semantic Scholar record IDs from complete pages and warns per paper only when a `next` offset remains at the cap.
- `--limit` controls the selected corpus size, not how many seed citation pages must be fetched. A small limit still expands all 18 seeds.
- The recorded `--limit 20` run was year-skewed (2024 had the largest count and 2025 had none) and hit the citation result cap for one seed, leaving 13,804 citations unfetched. Review the full-corpus dry-run before treating the corpus as representative.
- The live API workflow has not been verified with the required key. Automated tests use fakes, so they do not prove live API availability.
- Dry-run performs real API requests, but writes only to the cache. A non-dry run also writes JSONL files and downloads PDFs.
- Failed PDF details are printed for the current run but are not stored in the corpus files. If an earlier run recorded only a failure count, its exact transport reason cannot be recovered from the saved paper metadata and PDF files. A later normal run attempts each still-missing PDF once; there is no same-run retry loop.
- Every fixed seed is retained; the candidate eligibility filter is applied to non-seed candidates.

## 13. Be able to explain without AI

- [ ] Explain why the 18 seeds are reserved before candidate ranking.
- [ ] Explain how a candidate's seed-connection count is calculated.
- [ ] Explain what dry-run writes and what it does not write.
- [ ] Explain why citation pairs are saved only when both papers are selected.

## 14. Interview preparation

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

## 15. New words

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
