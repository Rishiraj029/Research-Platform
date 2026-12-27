# PaperGraph

PaperGraph compares vector RAG and graph-aware RAG on scientific paper questions.

## Data sources and attribution

F02 uses arXiv for papers and PDFs, and the Semantic Scholar Academic Graph API for paper
metadata and citation links. Credit both data sources in published work. The final report
must cite Kinney et al., ["The Semantic Scholar Open Data Platform"](https://arxiv.org/abs/2301.10140)
(2023).

## Start the project

Requirements:

- Python 3.11+
- `uv`
- Docker with Docker Compose

From the repository root:

```powershell
Copy-Item .env.example .env
docker compose up -d
cd backend
uv sync
uv run uvicorn app.main:app --reload
```

Open:

- API health: `http://localhost:8000/health`
- API docs: `http://localhost:8000/docs`
- Neo4j Browser: `http://localhost:7474`

Neo4j login uses `neo4j` and `papergraph` unless you changed `.env`.

## Test and lint

```powershell
cd backend
uv run pytest
uv run ruff check .
uv run ruff format --check .
```
