# Evaluation

This is the most important part of the project. Build it before tuning anything.

## Question set
150 questions in `backend/eval/questions/`.

| Type | Count | Example shape |
|------|-------|---------------|
| Single-hop | 45 | What does method X use to do Y? |
| Multi-hop | 45 | Which dataset is used by the paper that improves on X? |
| Comparative | 30 | How do X and Y differ in retrieval? |
| Unanswerable | 30 | Something the corpus does not contain |

Two files:
- `dev.jsonl` (50): use this while building and tuning.
- `test.jsonl` (100): freeze it before F07. Run it only for reported results.

Keep the same mix of types in both.

One line per question:
```json
{"id":"q001","type":"multi_hop","question":"...","answer":"...",
 "evidence":[{"paper_id":"...","quote":"exact sentence from the paper"}]}
```

**Why quotes and not chunk IDs:** chunking changes in F09. A chunk counts as correct if it contains the quote (compare after normalising spaces and line breaks).

## Who writes questions
The developer. An LLM may draft, but the developer checks every question and quote against the paper. Never create questions from the knowledge graph, because that favours system S4.

## Metrics

| Metric | Plain meaning |
|--------|---------------|
| Recall@k (k = 5, 10) | Share of the needed evidence found in the top k |
| MRR | How high the first correct chunk appears |
| Correctness | Does the answer match the reference answer |
| Faithfulness | Is each claim supported by the cited text |
| Abstention accuracy | Says "not enough evidence" when it should, and only then |
| Latency | p50 and p95 seconds (typical and slow cases) |
| Cost | Tokens and LLM calls per question, plus the one-time cost of building the graph |

Recall and MRR skip unanswerable questions.

## The LLM judge
Correctness and faithfulness are scored by an LLM with a fixed prompt. Before trusting it, the developer hand-labels 30 answers and we report how often the judge agrees. If agreement is low, fix the judge prompt first.

## Saving runs
Each run writes `backend/eval/runs/YYYY-MM-DD_HHMM_system.json` with: git commit, settings, model names, per-question results and totals. Runs are committed.

## Comparing systems
- Report results per question type, not only the average.
- Report a confidence interval for each difference (paired bootstrap: resample the questions many times and see how much the gap moves). With 100 questions, small gaps are often noise.
- Measure latency with the LLM cache off, or take it from the first uncached call.

## Graph quality
Hand-check 100 random extracted links against their quotes and report precision (share that are correct). Do this before judging S4.

## Ablations
Remove one part at a time (graph, reranker, structure-aware chunking) and measure the change.
