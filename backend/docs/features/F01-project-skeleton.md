# F01: Project skeleton

Status: DONE | Date: 2026-12-23 | Commit: d80ab26

## In one line
F01 provides the Python API and Neo4j database needed to start building PaperGraph.

## Why we need it
Features need a running API, database, configuration system and test setup.

## How it works
1. Docker Compose starts a pinned Neo4j community image and saves data in a volume.
2. Environment variables configure the database.
3. Docker Compose runs a Cypher healthcheck for Neo4j.
4. FastAPI serves a welcome page at `/` and a health route at `/health`.
5. The health route opens a Neo4j connection and reports whether the database can be reached.

## Files
| File | What it does |
|------|--------------|
| `docker-compose.yml` | Starts Neo4j, adds a Cypher healthcheck and saves data in a Docker volume. |
| `.env.example` | Lists the database settings. |
| `backend/pyproject.toml` | Defines Python dependencies and test/lint tools. |
| `backend/app/main.py` | Creates the FastAPI application. |
| `backend/app/api/home.py` | Serves the HTML welcome page at `/`. |
| `backend/app/config.py` | Reads database settings from environment variables. |
| `backend/app/dependencies.py` | Opens and closes Neo4j connections for requests. |
| `backend/app/graph/connection.py` | Checks whether Neo4j is reachable. |
| `backend/app/api/health.py` | Implements `GET /health`. |
| `backend/tests/test_health.py` | Tests healthy and unreachable database responses with a fake connection. |
| `backend/tests/test_home.py` | Tests the HTML welcome page response. |

## Main code to remember
- `Settings`: reads `NEO4J_URI`, `NEO4J_USERNAME` and `NEO4J_PASSWORD`.
- `Neo4jConnection.is_reachable()`: returns whether Neo4j answers a connectivity check.
- `health()`: combines API status with database status.

## Choices and trade-offs
Neo4j community 5.26 is pinned in Docker for repeatable local setup. FastAPI and Pydantic settings keep the API typed and environment-based.

## How to run it
```powers
Copy-Item .env.example .env
docker compose up -d
cd backend
uv sync
uv run uvicorn app.main:app --reload
```

Open `http://localhost:8000/health`. Both `api` and `neo4j` should be `"ok"`.

## How it is tested
```powershell
cd backend
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

The tests replace the real Neo4j connection with a fake, so they do not require Docker.

## Problems we hit and how we fixed them
The Docker healthcheck first had a 5-second timeout, but a direct `cypher-shell` check took 14.5 seconds. `cypher-shell` starts a JVM each time, so we raised the timeout to 30 seconds and set a 60-second startup period. We checked that the API reports Neo4j as unreachable while it is stopped and recovers after it starts again.

## Limits
It does not collect papers, generate answers or build a graph.

## Interview questions
**Q:** Why is the Neo4j connection check useful?
**A:** It separates API health from database health and makes the `GET /health` response honest.

## New words
| Word | Meaning |
|------|---------|
| Dependency | An object FastAPI creates and supplies to a route. |
| Lifecycle | When a resource is created and closed during a request or application run. |
