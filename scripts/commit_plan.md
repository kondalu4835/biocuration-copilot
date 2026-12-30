# Commit plan

A suggested order for committing as you read through and change the code. Commit each one when you have actually reviewed or run that part, and reword to match what you did. Git stamps the real dates.

1. `init` : .gitignore, .dockerignore
2. `env example and requirements` : .env.example, requirements.txt
3. `config and db` : api/__init__.py, api/config.py, api/db.py, scripts/__init__.py
4. `wip: trials ingestion` : scripts/ingest_trials.py
5. `pubmed ingestion` : scripts/ingest_pubmed.py
6. `synthetic sample so it runs offline` : data/samples, data/raw/.gitkeep
7. `tests for parsing` : tests/conftest.py, tests/test_ingest.py, pytest.ini
8. `chunking and index build` : scripts/corpus.py, scripts/build_index.py, tests/test_chunking.py
9. `hybrid retrieval` : api/services/__init__.py, api/services/retrieval.py
10. `rules router` : api/services/router.py, tests/test_retrieval.py
11. `add refusal path` : api/services/generation.py, api/prompts, tests/test_refusal.py
12. `api routes` : api/models.py, api/main.py, api/routes
13. `graph: trial links only` : scripts/build_graph.py, data/dicts
14. `graph lookup in api` : api/services/graph_service.py
15. `one page ui` : web/src, web/index.html, web config files
16. `docker compose` : docker-compose.yml, api/Dockerfile, web/Dockerfile, web/nginx.conf
17. `makefile` : Makefile
18. `eval script and questions` : scripts/run_eval.py, eval
19. `experiments` : experiments
20. `readme` : README.md
21. `docs` : docs, devlog.md, scripts/commit_plan.md
