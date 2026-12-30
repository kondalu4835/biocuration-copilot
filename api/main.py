from fastapi import FastAPI

from api import config  # noqa: F401  (sets up logging and loads .env)
from api.routes import ask, graph, search

app = FastAPI(title="biocuration-copilot")

# The web app talks to us through a proxy (vite in dev, nginx in compose), so no CORS setup.
app.include_router(ask.router)
app.include_router(search.router)
app.include_router(graph.router)


@app.get("/health")
def health():
    return {"ok": True}
