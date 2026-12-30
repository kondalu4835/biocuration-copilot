# biocuration-copilot

A RAG and knowledge-graph pipeline over ClinicalTrials.gov and PubMed that answers with citations and refuses when the evidence is thin.

I built this while applying for a Machine Learning (Core ML/AI) Developer role at Medvolt.AI in Pune, as a small version of the kind of stack biomedical curation needs.

## What it does

You ask a question about a trial or a paper. A rules-based router decides whether to look up an ID, walk a small graph, or run hybrid search (Qdrant plus BM25), and the answer comes back as JSON with citations that are checked against what was actually retrieved, so a model that invents an NCT number gets its answer thrown away. With no LLM configured it just lists the closest records.

## Why I built it

Retrieval demos usually answer everything, which is the wrong behaviour for biomedical work. I wanted one where refusing is a code path I can test, and where I can point at every step between the question and the citation.

## Quickstart

Needs Docker. Running on the host also needs Python 3.11 or newer and Node 22.

    cp .env.example .env
    make up
    make docker-index

Then open http://localhost:5173. This runs on the bundled sample of 50 trials, which are **synthetic** (IDs start with NCT99, they are not real studies). The first index build downloads the embedding model.

For real data, on the host:

    make install
    make ingest
    make docker-index

Without Docker: `make install index graph`, then `make api` and `make web` in two terminals. That path uses SQLite and Qdrant local mode. On Windows, run `make` from WSL.

## How it works

- Ingestion: two scripts write deduplicated JSONL to `data/raw/`.
- Index and graph: about 500-token chunks with 80 overlap, embedded into Qdrant; trial links to conditions, drugs, genes and PMIDs go into `data/graph.json`.
- Retrieval: NCT ID or PMID goes to a metadata lookup, "related to / linked to / pathway" goes to the graph, everything else to dense + BM25 merged with reciprocal rank fusion.
- Generation: OpenAI-compatible endpoint, else Ollama, else a retrieval-only stub. The prompt is in `api/prompts/answer.txt`.

Settings beyond `.env.example`: `NCBI_API_KEY`, `OLLAMA_BASE_URL`, `EMBED_BACKEND=hash` (no model download, smoke tests only), `USE_RERANKER=1`.

More in [docs/architecture.md](docs/architecture.md).

## Eval results

Not measured yet on real data. Run `make eval` after labelling `eval/questions.jsonl`.

| metric | value |
|---|---|
| questions | 14 |
| labelled | 7 |
| hit@1 | 0.571 |
| hit@5 | 1.0 |
| mrr | 0.762 |
| refusal_accuracy | 1.0 |
| false_refusals | 2 |
| citation_faithfulness | 1.0 |
| embedder | pritamdeka/S-PubMedBert-MS-MARCO |

Two labelled questions are refused by the current threshold; I left them rather than over-tune, because refusal accuracy on the should-refuse set is still 1.0.

## What I tried that didn't work

- Running `pytest` from the repo root collected `experiments/01_chunk_size_test.py`, because it matches the `*_test.py` pattern, and the script's early exit killed the whole run. `pytest.ini` now limits collection to `tests/`.
- Qdrant local mode printed an ImportError traceback when the index and eval scripts exited. Closing the client explicitly fixed it.

## Known issues

- Chunks are sized at 500 word-level tokens, but sentence-transformer models cap their input lower than that, so the tail of a long chunk is probably invisible to dense search. BM25 still sees it. Check the `max_seq_length` line in the index log.
- Refusal thresholds in `api/config.py` are guesses and need tuning on a labelled set.
- The graph route skips the evidence check, so "what is the share price linked to metformin" returns metformin trials.
- The graph is only trial links. Condition names are not mapped to MeSH, so near-duplicates stay separate.
- BM25 is rebuilt in memory at API start.
- Qdrant local mode allows one process at a time, so stop the API before re-indexing without Docker.
- TODO: label `expected_refs` in the eval set.
- TODO: move the inline styles out of `App.tsx`.
- The UI shows one generic error line and no detail.
- Not yet run: the Docker stack, the S-PubMedBert and MiniLM embedders, the reranker, Postgres, and ingestion against the live APIs.

## Next steps

Neo4j in place of the JSON graph, MeSH normalisation for conditions, a bigger labelled set, and incremental indexing.
