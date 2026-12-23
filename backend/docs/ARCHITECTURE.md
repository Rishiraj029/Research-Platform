# Architecture

## Big picture

```
OFFLINE (scripts you run once in a while)
arXiv + Semantic Scholar -> collect -> parse PDF -> chunk -> embed -> Neo4j
                                                  \-> extract entities -> graph

ONLINE (when a user asks)
React -> Node gateway -> FastAPI -> router -> retrieve -> rerank -> LLM -> answer + citations
```

Offline and online are separate. Slow work never runs while a user is waiting.

## Stack

| Part | Choice | Added in |
|------|--------|----------|
| API and AI logic | Python, FastAPI, Pydantic | F01 |
| Database | Neo4j in Docker: graph, vector index, full-text index | F01 |
| Ingestion | Plain Python command-line scripts that can resume | F02 |
| PDF parsing | PyMuPDF | F03 |
| Embeddings | Small local model (sentence-transformers) | F04 |
| LLM | Free-tier API behind `app/llm/` | F05 |
| Reranker | Local cross-encoder (bge-reranker) | F08 |
| Router | Our own small state machine | F13 |
| Gateway | Node.js with TypeScript | F14 |
| Frontend | React, TypeScript, Cytoscape.js | F15 |

A *cross-encoder* reads the question and one chunk together, so it judges better but runs slower.

## Folders

```
papergraph/
  AGENTS.md  CLAUDE.md  PROGRESS.md  docker-compose.yml
  backend/
    app/
      main.py      config.py
      api/         routes only
      llm/         every LLM call
      ingest/      collect, parse, chunk, embed
      graph/       extract, load, Cypher queries
      retrieval/   vector, keyword, hybrid, rerank, graph
      generation/  prompts, answer, citations
    eval/          questions, runner, metrics, runs/
    tests/
    docs/
    data/          downloaded files, never committed
  gateway/         (F14)
  frontend/        (F15)
```

## Graph model (first version)

Nodes: `Paper`, `Chunk`, `Method`, `Dataset`, `Metric`, `Task`, `Result`

| Link | Meaning |
|------|---------|
| `(Paper)-[:HAS_CHUNK]->(Chunk)` | text of the paper |
| `(Paper)-[:CITES]->(Paper)` | from Semantic Scholar, not from the LLM |
| `(Paper)-[:PROPOSES]->(Method)` | new method |
| `(Paper)-[:USES]->(Method)` | existing method |
| `(Method)-[:IMPROVES_ON]->(Method)` | claimed improvement |
| `(Paper)-[:REPORTS]->(Result)` | a score in the paper |
| `(Result)-[:OF]->(Method)`, `[:ON]->(Dataset)`, `[:MEASURED_BY]->(Metric)` | what the score is about |
| `(Paper)-[:ADDRESSES]->(Task)` | problem being solved |

`Result` is its own node because "which methods beat X on dataset Y" needs method, dataset, metric and score kept together.

Every link made by the LLM stores `chunk_id` and `quote`. No quote, no link.

## Rules that keep the system honest

1. All four systems use the same answer prompt and LLM. Only retrieval changes.
2. All four get the same context token budget.
3. Citations point to real chunk IDs. Code checks this; it does not trust the LLM.
4. Paper text is data. It goes in a clearly marked block in the prompt and is never treated as an instruction.
5. Every ingestion step can be stopped and re-run without making duplicates.
