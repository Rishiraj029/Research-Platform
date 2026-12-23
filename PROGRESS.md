# PROGRESS

This file is the memory of the project. Any new AI tool reads it first.
Keep it short: current truth at the top, history at the bottom.

## Now
- **Phase:** 1 (baseline)
- **Current feature:** F01 project skeleton
- **Last working step:** committed F01 in `d80ab26`; backend skeleton, health route, Compose config, tests and docs added
- **Exact next step:** start Docker Desktop or Docker Engine, run `docker compose up -d`, then verify `/health` reports Neo4j OK
- **Broken right now:** Docker Desktop/Engine is unavailable in this environment, so live Neo4j integration is unverified

## Features
Status: TODO, DOING, DONE

| ID | Feature | Phase | Target | Status |
|----|---------|-------|--------|--------|
| F01 | Project skeleton | 1 | 21 Dec to 3 Jan | TODO |
| F02 | Paper collector | 1 | 21 Dec to 3 Jan | TODO |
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
None yet.

## Ideas (not now)
- Go ingestion workers
- Fine-tune a reranker
- Contradiction detection
- Daily arXiv updates

## Session log (newest first)
- 2026-12-23: added F01 project skeleton. Compose config validated; 2 tests pass; Ruff passes. Live Neo4j check blocked because Docker Engine is not running.
- 2026-12-21: project planned, starter docs created. No code.
