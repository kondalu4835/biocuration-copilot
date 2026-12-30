# devlog

## 2026-12-30

First pass written with Claude. I still need to read through all of it before I call it mine.

Pipeline runs on the 50 synthetic trials with the hashing embedder. 50 chunks, 105 triples.

pytest picked up the chunk size experiment as a test and died. Added pytest.ini.

Eval on the sample: the sourdough question is refused, and so are the three PubMed ones, which is expected with no abstracts. No hit@k yet because nothing is labelled.

Still untested: real data, real embedding models, docker.

## 2026-12-30 - Docker install on Windows

Docker Desktop installed fine, though the PowerShell window I already had open didn't pick up the PATH update. I refreshed it with `$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')` and docker commands worked after that. the first build took around 4 minutes on CPU; rebuilds after that take about 3 seconds since the Python and Node layers are cached.

## 2026-12-30 - First real-data ingest

`ingest_trials --scale 0.1` wrote 500 studies and skipped 21 duplicates in 11 seconds. `ingest_pubmed --per-term 100` wrote 493 abstracts across 5 MeSH terms. `build_index` turned 993 documents into 1317 chunks and pushed them to Qdrant. `build_graph` produced 500 trials and 2130 triples, with no trial-paper links yet because MeSH normalisation is not in.

## 2026-12-30 - First labelled eval

I filled `expected_refs` by grepping the raw JSONL files for each question term. I tried `MIN_DENSE_SCORE=0.45` with `MIN_TERM_OVERLAP=1` and got 6 false refusals, because the PubMedBert cosine scale is different from what I guessed. I dropped it to `MIN_DENSE_SCORE=0.35` with `MIN_TERM_OVERLAP=0` and got 2 false refusals, refusal accuracy still 1.0, hit@5 1.0, citation_faithfulness 1.0. I stopped there.
