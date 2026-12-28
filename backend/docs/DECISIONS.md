# Decisions

Why we chose things. Add a new entry when a choice changes. Do not delete old ones.

Format: decision, other option, reason, when to think again.

## D01: Neo4j for graph, vectors and keywords
- **Other option:** Neo4j plus a separate vector database.
- **Reason:** one service to run. Its full-text index (Lucene) ranks with BM25.
- **Again if:** search is too slow or the features are not enough.

## D02: Neo4j in Docker on the laptop
- **Other option:** AuraDB Free (hosted, with node and link limits).
- **Reason:** repeatable and no account limits.
- **Again if:** the laptop cannot run it.

## D03: Scripts before job queues
- **Other option:** Celery or Go workers with Redis.
- **Reason:** 500 papers is small. A script that can resume is enough.
- **Again if:** we add daily updates.

## D04: Local embeddings and reranker
- **Other option:** hosted embedding API.
- **Reason:** free, no rate limit, same results every run.

## D05: Free-tier LLM behind one module, with a cache
- **Other option:** local model with Ollama.
- **Reason:** better quality on a laptop without a GPU. Limits change often, so the provider must be easy to swap.
- **Note:** free tiers may use your data for training. Send only public paper text.
- **Again if:** limits block extraction or evaluation.

## D06: Own router before LangGraph
- **Other option:** LangGraph from the start.
- **Reason:** we have few routes, and writing it teaches how it works.
- **Again if:** the flow gets loops and many steps.

## D07: Python backend first, Node gateway later
- **Other option:** build the full stack at once.
- **Reason:** the research result matters most. It must not wait for the UI.

## D08: Gold evidence is stored as quotes
- **Other option:** chunk IDs.
- **Reason:** quotes survive a change of chunking.

## D09: Pin Neo4j Community 5.26 in Docker
- **Other option:** an unpinned Neo4j tag or a newer major version.
- **Reason:** repeatable setup and a supported environment for local vector and graph features.
- **Again if:** 5.26 reaches end of support or a required Neo4j feature is missing.

## D10: Give the Neo4j healthcheck time to run
- **Other option:** a 5-second timeout.
- **Reason:** `cypher-shell` starts a JVM each time. A local check took 14.5 seconds, so the healthcheck uses a 30-second timeout, 30-second interval, five retries and a 60-second startup period.
- **Again if:** the check is still flaky; measure and report the timings before changing the timeout.

## D11: Keep a fixed-seed, one-hop paper corpus
- **Other option:** random papers or a two-hop citation expansion.
- **Reason:** retaining the 18 approved seeds and ranking one-hop candidates by distinct seed connections makes a small corpus connected and explainable.
- **Again if:** the first corpus does not provide enough coverage for the retrieval questions.

## D12: Read application settings from the repository-root environment file
- **Other option:** resolve `.env` relative to the current working directory.
- **Reason:** project commands run from `backend/`, while `.env.example` and Docker Compose use the repository root.
- **Again if:** separate environment files are needed for different services.

## D13: Allow slower public Semantic Scholar access without a key
- **Other option:** make an API key mandatory for every collector run.
- **Reason:** most Graph API endpoints support public access; five-second pacing is more cautious without a key, while an optional key enables the authenticated one-second pace.
- **Again if:** the collector's endpoints begin requiring authentication or anonymous requests are consistently throttled.

## D14: Require authenticated, shared Semantic Scholar request pacing
- **Other option:** keep anonymous access and choose a request delay from settings.
- **Reason:** the collector now requires the API key and uses one synchronous client for every endpoint, pacing every request and retry by at least 1.2 seconds to stay below the provider's cumulative one-request-per-second limit.
- **Supersedes:** D13.
- **Again if:** Semantic Scholar changes its authentication or rate-limit rules.

## D15: Separate missing reference records from capped pagination
- **Other option:** report every `referenceCount` mismatch as a per-paper cut-off warning.
- **Reason:** complete reference pages can still contain fewer records with Semantic Scholar paper IDs than the paper's reported reference count. Aggregate those gaps, and reserve per-paper cut-off warnings for pagination that is still open at the collector's result cap.
- **Again if:** Semantic Scholar changes the meaning of `referenceCount` or its pagination response.
