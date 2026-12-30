# Architecture

    +------------------+      +------------------+      +------------------+      +------------------+
    |    Ingestion     |      |  Index / Graph   |      |    Retrieval     |      |    Generation    |
    |                  |      |                  |      |                  |      |                  |
    | ingest_trials.py |----->| build_index.py   |----->| router.py        |----->| generation.py    |
    | ingest_pubmed.py |      | build_graph.py   |      | retrieval.py     |      | answer.txt       |
    |                  |      | Qdrant, SQL,     |      | graph_service.py |      | LLM or stub      |
    |   JSONL files    |      | graph.json       |      |                  |      |                  |
    +------------------+      +------------------+      +------------------+      +------------------+

**Ingestion** pulls from the two public APIs and writes one JSON record per line, deduplicated by NCT ID or PMID.

**Index / Graph** turns those records into vectors in Qdrant, rows in Postgres or SQLite, and a list of triples.

**Retrieval** picks one of three routes with a plain if/elif and returns at most five records.

**Generation** refuses first if the evidence is weak, then asks the model, then drops any citation that was not retrieved and refuses if none are left.

The web page calls `/ask` through a proxy. `/search` and `/graph` are there for debugging.
