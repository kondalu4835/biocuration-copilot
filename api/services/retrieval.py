import hashlib
import json
import logging
import re

import numpy as np
from qdrant_client import QdrantClient, models
from rank_bm25 import BM25Okapi

from api import config, db
from api.services import graph_service, router

log = logging.getLogger(__name__)

STOPWORDS = set(
    "a an and are as at be been but by can do does for from has have how in into is it its of on or "
    "that the their there these this to was were what when where which who why will with "
    "any about trial trials study studies paper papers related linked pathway evidence "
    "tested testing being used using tell me list show".split()
)


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def content_terms(text: str) -> set[str]:
    # crude plural strip so "statins" matches "statin"
    return {t[:-1] if len(t) > 3 and t.endswith("s") else t for t in tokenize(text) if t not in STOPWORDS}


class HashEmbedder:
    """Bag of hashed words. No download, no semantics. Last resort and for tests."""

    kind = "hash"
    name = "hash-512"
    dim = 512

    def encode(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype="float32")
        for i, text in enumerate(texts):
            for term in content_terms(text):
                slot = int(hashlib.md5(term.encode()).hexdigest(), 16) % self.dim
                out[i, slot] += 1.0
            norm = np.linalg.norm(out[i])
            if norm:
                out[i] /= norm
        return out


class STEmbedder:
    kind = "st"

    def __init__(self, name: str):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(name, device="cpu")
        self.name = name
        self.dim = len(self.model.encode("dimension probe"))
        log.info("embedder %s dim=%d max_seq_length=%s", name, self.dim, self.model.max_seq_length)

    def encode(self, texts: list[str]) -> np.ndarray:
        return self.model.encode(texts, normalize_embeddings=True, show_progress_bar=len(texts) > 200)


def load_embedder(name: str | None = None):
    """With a name (from index_meta.json) load exactly that, otherwise pick one."""
    if name == HashEmbedder.name or (name is None and config.EMBED_BACKEND == "hash"):
        return HashEmbedder()
    for candidate in [name] if name else config.EMBED_MODELS:
        try:
            return STEmbedder(candidate)
        except Exception as exc:
            log.warning("could not load %s: %s", candidate, exc)
    if name or config.EMBED_BACKEND == "st":
        raise RuntimeError("embedding model unavailable, see warnings above")
    log.warning("falling back to the hashing embedder, retrieval quality will be poor")
    return HashEmbedder()


def qdrant_client() -> QdrantClient:
    if config.QDRANT_URL:
        return QdrantClient(url=config.QDRANT_URL, timeout=30)
    return QdrantClient(path=config.QDRANT_PATH)


def rrf_merge(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, key in enumerate(ranking, start=1):
            scores[key] = scores.get(key, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))


class Retriever:
    def __init__(self, chunks: list[dict], embedder, client: QdrantClient):
        self.chunks = {c["chunk_id"]: c for c in chunks}
        self.ids = list(self.chunks)
        self.bm25 = BM25Okapi([tokenize(self.chunks[i]["text"]) or ["_"] for i in self.ids])
        self.embedder = embedder
        self.client = client
        self.reranker = None

    @classmethod
    def from_disk(cls):
        if not config.INDEX_META_PATH.exists():
            raise RuntimeError("no index found, run `make index` first")
        meta = json.loads(config.INDEX_META_PATH.read_text())
        with open(config.CHUNKS_PATH, encoding="utf-8") as fh:
            chunks = [json.loads(line) for line in fh]
        return cls(chunks, load_embedder(meta["embedder"]), qdrant_client())

    def dense(self, query: str, limit: int) -> list[tuple[str, float]]:
        vec = self.embedder.encode([query])[0].tolist()
        res = self.client.query_points(config.COLLECTION, query=vec, limit=limit, with_payload=True)
        return [(p.payload["chunk_id"], p.score) for p in res.points]

    def sparse(self, query: str, limit: int) -> list[str]:
        terms = [t for t in tokenize(query) if t not in STOPWORDS]
        scores = self.bm25.get_scores(terms)
        order = np.argsort(scores)[::-1][:limit]
        return [self.ids[i] for i in order if scores[i] > 0]

    def hybrid(self, query: str, limit: int = 5) -> list[dict]:
        dense = self.dense(query, 30)
        dense_scores = dict(dense)
        merged = rrf_merge([[c for c, _ in dense], self.sparse(query, 30)])
        hits, seen = [], set()
        for chunk_id, score in merged:
            chunk = self.chunks.get(chunk_id)
            if chunk is None or chunk["id"] in seen:
                continue
            seen.add(chunk["id"])
            hits.append({**chunk, "score": score, "dense_score": dense_scores.get(chunk_id, 0.0)})
            if len(hits) >= limit * 3:
                break
        if config.USE_RERANKER and hits:
            hits = self.rerank(query, hits)
        return hits[:limit]

    def rerank(self, query: str, hits: list[dict]) -> list[dict]:
        if self.reranker is None:
            from sentence_transformers import CrossEncoder

            self.reranker = CrossEncoder(config.RERANK_MODEL, device="cpu")
        scores = self.reranker.predict([(query, h["text"]) for h in hits])
        order = sorted(range(len(hits)), key=lambda i: -scores[i])
        return [hits[i] for i in order]

    def by_ids(self, doc_ids: list[str]) -> list[dict]:
        hits = []
        for doc_id in doc_ids:
            row = db.get_document(doc_id)
            if row:
                body = row.pop("body")
                hits.append({**row, "text": body, "score": 1.0, "dense_score": 1.0})
        return hits

    def retrieve(self, question: str, limit: int = 5) -> tuple[str, list[dict]]:
        kind = router.route(question)
        if kind == "metadata":
            # an unknown ID returns nothing on purpose, so we refuse instead of guessing
            return kind, self.by_ids(router.extract_ids(question))
        elif kind == "graph":
            hits = self.by_ids(graph_service.related_trials(question, limit))
            if hits:
                return kind, hits
            return "hybrid", self.hybrid(question, limit)
        else:
            return kind, self.hybrid(question, limit)


_retriever: Retriever | None = None


def get_retriever() -> Retriever:
    global _retriever
    if _retriever is None:
        _retriever = Retriever.from_disk()
    return _retriever
