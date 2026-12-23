# PaperGraph

PaperGraph compares vector RAG and graph-aware RAG on scientific paper questions.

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
