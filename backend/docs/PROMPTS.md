# Prompts for your coding agent

Use one feature prompt per new chat. The rules in `AGENTS.md` already cover planning, tests, commits and feature docs, so the prompts stay short.

After you paste a prompt: read the plan, ask questions, then say `go`.

---

## Helper prompts

### Start or switch tools
```
Read AGENTS.md and follow "Start of every session". Do not change code yet.
Tell me where we are, what is broken, and the next step.
```

### Before your quota ends
```
Stop new work. Update PROGRESS.md so another AI tool with no memory of this chat
can continue: what is done, what is half done (file names), what failed, and the
exact next step. Commit work in progress on the current branch.
```

### Review (use a NEW chat, or a different tool)
```
You are a strict senior reviewer. Read AGENTS.md, then the diff of this branch
against main. Do not edit code. Find bugs, missing tests, security problems,
and anything added that the feature did not ask for. Rank by importance, with
file and line. Say clearly if something is fine.
```

### Bug
```
Problem: <what I did>
Expected: <...>
Got: <paste the full error>
First reproduce it. Then explain the likely cause in simple words. Write a test
that fails, then fix it, then show the test passing. Do not change unrelated code.
```

### Interview practice
```
Read backend/docs/features/<file>. Ask me 5 interview questions, one at a time.
Wait for my answer, correct me kindly, and check the code if my answer and the
doc disagree.
```

---

## Phase 1: baseline

### F01 Project skeleton
```
Build F01: project skeleton.
Goal: a clean repo where FastAPI and Neo4j run.
Include: git init; folders from ARCHITECTURE.md (only the backend ones for now);
uv project; ruff and pytest; docker-compose.yml with a pinned Neo4j version and a
saved volume; config from environment variables; .env.example;
GET /health that reports if Neo4j is reachable; README with setup steps.
Keep the existing docs and .gitignore.
Not now: any paper, LLM or embedding code.
Done when: docker compose up -d, then /health shows API and database OK, and tests
and lint pass. Show me the output.
```

### F02 Paper collector
```
Build F02: paper collector.
Goal: about 500 RAG research papers that are connected by citations.
Include: a seed list of 15-20 known papers that I approve first; follow references
and citations with Semantic Scholar; rank candidates by links to the seeds; save
metadata and citation pairs; download PDFs from arXiv; rate limits from AGENTS.md;
retry with backoff; safe to stop and re-run; a --limit option.
Check the current API docs before writing the calls.
Not now: PDF parsing.
Done when: a run with --limit 20 works, running it again adds no duplicates, and a
summary shows paper count, citation links and failed downloads.
```

### F03 PDF parsing and fixed chunks
```
Build F03: parse PDFs and make fixed-size chunks.
Goal: the simple baseline chunking. Do not make it clever; F09 improves it and we
must compare them.
Include: text with page numbers; fixed token size with overlap, set in config;
size must fit the embedding model's input limit; stable chunk IDs; remove the
reference list; store Paper and Chunk nodes; record papers that fail to parse.
Done when: all downloaded papers are processed, you print counts and failures, and
I have looked at 5 random chunks next to their PDF pages.
```

### F04 Embeddings and vector search
```
Build F04: embeddings and vector search (system S1 retrieval).
Include: a small local embedding model (show me 2 options, with size and input
limit); batch embedding that skips chunks already done; Neo4j vector index;
search(question, k) returning chunk, paper, page and score; an endpoint for it.
Not now: keyword search, reranker, LLM.
Done when: I ask 5 questions and the results look sensible, and tests pass with a
fake embedder.
```

### F05 Baseline answer with citations
```
Build F05: answer questions using S1 retrieval.
Include: app/llm with a provider interface, cache on disk, retry on rate limits,
token and time logging; show me 2 current free-tier providers from their official
pages before choosing; answer prompt that uses only the given chunks and marks
paper text as data; citations checked in code against retrieved chunk IDs; the
reply "not enough evidence" when support is missing; POST /ask.
Done when: one answerable and one unanswerable question behave correctly, and I can
open each cited passage.
```

### F06 Evaluation harness
```
Build F06: the evaluation harness. Follow EVALUATION.md exactly.
Include: question file format and a validator that checks each quote exists in its
paper; a helper that drafts candidate questions for ME to check and edit; metrics;
the LLM judge; a runner: run --system S1 --split dev; a hand-labelling tool for 30
answers; a markdown summary of any run.
Add tests for every metric using tiny examples I can check by hand.
Done when: S1 runs on the dev questions we have, and a run file is saved.
```

---

## Phase 2: better retrieval

### F07 Keyword and hybrid search (S2)
```
Before starting, confirm with me that test.jsonl is complete and frozen.
Build F07: Neo4j full-text (BM25) search and hybrid search.
Merge the two result lists with Reciprocal Rank Fusion (combines by rank position,
so the two score scales do not matter). Clean special characters from queries.
Done when: S2 runs on dev and you show S1 vs S2 per question type, with 3 examples
where S2 helped and 3 where it did not.
```

### F08 Reranker (S3)
```
Build F08: cross-encoder reranker on the hybrid candidates.
Candidate count and final k come from config. Check speed on my machine first and
propose a smaller model if it is too slow.
Done when: S3 runs on dev and you show quality and latency against S2.
```

### F09 Structure-aware chunking
```
Build F09: chunk by section and paragraph, keep tables with their captions, and add
the paper title and section name to each chunk.
Keep fixed chunking available through config so we can compare. Show me 2 parsing
options first.
Done when: S1-S3 are run on dev with both chunkings and you recommend one with numbers.
```

---

## Phase 3: the graph

### F10 Entity and relation extraction
```
Build F10: extract the entities, links and results in ARCHITECTURE.md.
First, estimate tokens and requests for all papers and compare with my provider's
current limits. Propose what to send (for example abstract, method and results
sections) so it fits.
Include: structured output checked by Pydantic; a quote for every link, verified to
exist in the chunk; cache; resume; merge duplicate names (same method written two
ways) with a list I can review; a tool to sample 100 links for me to label.
Run on 10 papers and show me the output before running everything.
Done when: precision on my labels is reported.
```

### F11 Build the graph
```
Build F11: load the extracted data into Neo4j.
Include: uniqueness constraints; MERGE so re-running adds nothing; CITES links from
F02 data; graph statistics (node and link counts, papers with no links).
Done when: loading twice gives the same counts, and you give me 5 Cypher queries
with plain explanations that I can run in Neo4j Browser.
```

### F12 Graph-aware retrieval (S4)
```
Build F12: graph retrieval combined with S3.
Start simple: find entities in the question, walk 1-2 links, collect the quoted
chunks, add them to the candidates, then rerank. Use fixed, parameterised Cypher
templates; do not run Cypher written freely by the LLM.
Keep the same context budget as S1-S3. Log which path found each chunk.
Done when: S4 runs on dev and you show where it beats or loses to S3, per type.
```

---

## Phase 4: product

### F13 Query router
```
Build F13: a small router that picks a path: simple lookup, comparison, graph
question, or reading path. Cap the number of steps. Log the choice and why.
Done when: routing accuracy is measured on hand-labelled dev questions, and router
on vs off is compared for quality, latency and cost.
```

### F14 Node gateway with login and streaming
```
Build F14: Node.js TypeScript gateway in gateway/.
Include: register and login with hashed passwords (show me 2 session options
first); rate limit per user; validated input; answer streaming with Server-Sent
Events (the server sends the answer piece by piece) from FastAPI through the
gateway; FastAPI not exposed publicly.
Done when: tests cover wrong password, missing login and rate limit, and curl shows
a streamed answer.
```

### F15 React UI with graph view
```
Build F15: React TypeScript UI in frontend/.
Screens: login; ask a question with a streaming answer; clickable citations that
open the passage; a small graph of the retrieval path (Cytoscape.js).
Show loading, empty, error and "not enough evidence" states. Treat paper text as
plain text, never as HTML.
Done when: the full flow works in the browser and you give me a checklist to test it.
```

---

## Phase 5: finish

### F16 Final evaluation, deploy, report
```
Build F16 in small steps, asking me before each:
1. Run S1-S4 on the test set, with confidence intervals and ablations.
2. Plots and tables made by scripts from saved run files.
3. Tracing for each request (show me 2 options).
4. One-command start with Docker Compose.
5. Report outline in docs/REPORT.md: question, method, results, failures,
   limitations. I write the conclusions; you check every number against run files.
```
