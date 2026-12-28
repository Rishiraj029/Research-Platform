# PROGRESS

This file is the memory of the project. Any new AI tool reads it first.
Keep it short: current truth at the top, history at the bottom.

## Now
- **Phase:** 1 (baseline)
- **Current feature:** F02 paper collector (20-paper real run recorded; full-corpus review pending)
- **Last working step:** updated the F02 guide from the recorded `--limit 20` output, including the year skew and seed citation truncation
- **Exact next step:** from `backend`, run `uv run python -m app.ingest.collect --dry-run` and review the full-corpus ranking and cutoff warnings before F03
- **Broken right now:** the recorded 20-paper run is year-skewed and one seed's citation list was capped; a full 500-paper run summary has not been recorded here

## Features
Status: TODO, DOING, DONE

| ID | Feature | Phase | Target | Status |
|----|---------|-------|--------|--------|
| F01 | Project skeleton | 1 | 21 Dec to 3 Jan | DONE |
| F02 | Paper collector | 1 | 21 Dec to 3 Jan | DOING |
| F03 | PDF parsing and fixed chunks | 1 | 21 Dec to 3 Jan | TODO |
| F04 | Embeddings and vector search | 1 | 21 Dec to 3 Jan | TODO |
| F05 | Baseline answer with citations | 1 | 21 Dec to 3 Jan | TODO |
| F06 | Evaluation harness | 1 | 21 Dec to 3 Jan | TODO |
| F07 | Keyword and hybrid search | 2 | 4 to 17 Jan | TODO |
| F08 | Reranker | 2 | 4 to 17 Jan | TODO |
| F09 | Structure-aware chunking | 2 | 4 to 17 Jan | TODO |
| F10 | Entity and relation extraction | 3 | 18 Jan to 7 Feb | TODO |
| F11 | Build the graph | 3 | 18 Jan to 7 Feb | TODO |
| F12 | Graph-aware retrieval | 3 | 18 Jan to 7 Feb | TODO |
| F13 | Query router | 4 | 8 to 21 Feb | TODO |
| F14 | Node gateway with login and streaming | 4 | 8 to 21 Feb | TODO |
| F15 | React UI with graph view | 4 | 8 to 21 Feb | TODO |
| F16 | Final evaluation, deploy, report | 5 | 22 Feb to 14 Mar 2027 | TODO |

## Results so far
No runs yet. Add one line per evaluation run: date, run file, system, main numbers.

## Known issues
- The full keyed F02 dry-run and full collection remain for the user to verify. Tests use fakes and intentionally make no external API requests.

## Ideas (not now)
- Go ingestion workers
- Fine-tune a reranker
- Contradiction detection
- Daily arXiv updates
- Custom MCP server for PaperGraph tools

## Session log (newest first)
- 2026-12-28: documented the actual `--limit 20` normal-run output previously supplied by the user: 20 selected papers, 94 internal links, year counts `{2020: 4, 2021: 1, 2022: 1, 2023: 4, 2024: 9, 2026: 1}`, and 13,804 citations not fetched for one capped seed. Clarified that this does not verify a full 500-paper run. No API calls made.
- 2026-12-28: checked existing corpus and PDF files without API calls: found missing PDFs for arXiv `2605.05409` (Agentic Retrieval-Augmented Generation for Financial Document Question Answering) and `2603.07379` (SoK: Agentic Retrieval-Augmented Generation (RAG): Taxonomy, Architectures, Evaluation, and Research Directions). The original failure reasons were not persisted. Real-run summaries now print one line per failed download with ID, title, and recorded reason; focused runner tests pass. No retries were added and no API calls were made.
- 2026-12-27: audited cached references for the user's 20-paper run: all 20 final pages had `next = null`, none reached the 9,999 cap, and 19 had fewer unique returned IDs than `referenceCount` (including RAG: 67/68; REALM: 41/42 with one null ID). Added aggregate complete-list reporting, retained per-paper warnings only for true cap cutoffs, and ranked the dry-run preview with seeds excluded from the lowest list. Full suite: 39 passed; Ruff passed. No live calls or cache/data changes.
- 2026-12-27: fixed the cached reference-page failure for entries whose `citedPaper.paperId` is null. The offending cached page had 42 rows (41 string IDs and one null ID); the collector already skips unresolved IDs. The page now passes validation. Full suite: 37 passed (one existing Starlette deprecation warning); Ruff lint and format checks pass. No API calls made by the agent and no cache/data files changed.
- 2026-12-27: completed F02 key enforcement, 1.2-second shared pacing, response validation, redirect refusal, atomic cache/corpus writes, CLI simplification, and Semantic Scholar/arXiv attribution. Full suite: 36 passed (one existing Starlette deprecation warning); Ruff lint and format checks pass. No live API requests or cache/data deletions. Next: user reviews the guide and chooses whether to run the keyed dry-run.
- 2026-12-27: required the Semantic Scholar API key, enforced 1.2-second request spacing across endpoints/retries, rejected incomplete responses before caching, blocked redirects, and made cache/data writes atomic. Focused tests: 20 passed; Ruff passed. No live API requests or data deletions. Next: update attribution/docs and run the full suite.
- 2026-12-27: checked F02 guide against current implementation and developer's live-run output. Clarified that the live preview is still pending, anonymous calls have been rate-limited, and the top-30 list starts with reserved seeds. No code changes.
- 2026-12-27: made CLI exit codes explicit and tested success (`0`) and rate-limit stop (`1`) paths. Full suite: 28 passed; Ruff passes. No API requests made.
- 2026-12-26: finished no-key behavior, 5-second no-key/1-second keyed pacing with override, capped 429 backoff, cache-resume handling, and F02 docs. Full suite: 28 passed; Ruff passes. No live collection run. Exact next step: user reviews `--limit 20 --dry-run`.
- 2026-12-26: capped exponential 429 backoff (60 seconds), kept `Retry-After`, and added a clean stop message that directs reruns to cached work. Fake tests verify a 429-then-success and stop/rerun behavior. Full suite: 28 passed; Ruff passes.
- 2026-12-26: made Semantic Scholar keys optional; no-key runs print the requested notice and pace requests at 5 seconds (1 second with a key), with an environment override. Full suite: 25 passed; Ruff passes.
- 2026-12-26: fixed F02 settings to load the repository-root `.env` regardless of current directory; added the API-key placeholder and tests. No key was found at that time, which prompted the following no-key mode.
- 2026-12-26: completed F02 documentation and recorded the one-hop corpus decision; summary-output assertions pass. Full suite: 20 passed; Ruff passes. No live API calls were made. User's live checks: `--dry-run` and `--limit 20`.
- 2026-12-26: added and tested warnings for truncated selected-paper reference lists; dry-run tests verify top/lowest 30 output and seed truncation warnings. Full test suite: 20 passed; Ruff passes.
- 2026-12-26: completed the F02 CLI/storage and dry-run summary; reserved all 18 seeds before ranking candidates. Full test suite: 17 passed; Ruff and CLI `--help` pass. Next: surface selected-reference truncation warnings and finish docs; no live API collection run.
- 2026-12-26: started F02 on `feat/F02-collector`; added a disk cache, rate-limited Semantic Scholar client, one-hop RAG topic filter/ranking, internal citation collection and resumable arXiv downloads. 11 collector tests and Ruff pass.
- 2026-12-24: raised the Neo4j healthcheck timeout to 30 seconds after `cypher-shell` took 14.5 seconds; verified healthy, stop/unreachable and start/recovery behavior, 3 tests, Ruff and `.env` ignore.
- 2026-12-23: finished F01 verification. Docker Compose is healthy, 2 tests pass, Ruff passes, `/health` handles stop/restart, and `.env` is ignored.
- 2026-12-23: fixed the added homepage route by moving it into `app/api/home.py`; added a homepage test.
- 2026-12-23: added F01 project skeleton and initial implementation.
- 2026-12-21: project planned, starter docs created. No code.
