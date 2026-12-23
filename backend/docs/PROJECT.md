# PaperGraph: what we are building

## Research question
When does GraphRAG beat plain vector RAG on questions about scientific papers, and what does it cost in latency, money and complexity?

A clear "the graph did not help here, and this is why" is a valid result.

## Words used here
- **RAG:** find relevant text first, then ask an LLM to answer using it.
- **Vector search:** find text with a similar meaning.
- **BM25:** find text with matching words.
- **Reranker:** a slower, more careful model that reorders the top results.
- **Knowledge graph:** things (papers, methods, datasets) joined by named links.
- **Multi-hop question:** needs facts from two or more places.

## What the system does
1. Collects about 500 papers and their citation links.
2. Splits them into chunks and stores embeddings.
3. Builds a graph of papers, methods, datasets, metrics and results.
4. Answers questions, cites the exact passage, and says "not enough evidence" when the papers do not support an answer.
5. Compares four systems on the same questions.

| System | Retrieval |
|--------|-----------|
| S1 | Vector only |
| S2 | Vector + BM25 |
| S3 | S2 + reranker |
| S4 | S3 + graph |

## Domain
Retrieval-augmented generation research. It is narrow, and you can learn it while checking the answers.

## Corpus rule
Do not pick 500 random papers. Start from 15 to 20 well-known seed papers and follow references and citations. A graph is only useful when papers are connected.

## Constraints
- Solo student developer, 12 weeks (21 Dec 2026 to 14 Mar 2027).
- Free tools only. Assume a laptop with 8 GB or more of RAM and no GPU.

## Not doing (for now)
Multiple domains, user file uploads, mobile app, Kubernetes, model training.
