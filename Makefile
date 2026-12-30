PYTHON ?= python
DC = docker compose

.PHONY: install ingest index graph api web up down docker-index eval test

install:
	$(PYTHON) -m pip install -r requirements.txt
	cd web && npm ci

ingest:
	$(PYTHON) -m scripts.ingest_trials
	$(PYTHON) -m scripts.ingest_pubmed

index:
	$(PYTHON) -m scripts.build_index

graph:
	$(PYTHON) -m scripts.build_graph

api:
	$(PYTHON) -m uvicorn api.main:app --reload --port 8000

web:
	cd web && npm run dev

up:
	$(DC) up --build -d

down:
	$(DC) down

# same as index + graph, but inside the api container so it fills compose postgres and qdrant
docker-index:
	$(DC) exec api python -m scripts.build_index
	$(DC) exec api python -m scripts.build_graph
	$(DC) restart api

eval:
	$(PYTHON) -m scripts.run_eval

test:
	$(PYTHON) -m pytest -q
