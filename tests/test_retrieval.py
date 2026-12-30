import pytest
from qdrant_client import QdrantClient, models

from api import config
from api.services import retrieval
from api.services.router import route


def make_retriever():
    chunks = [
        {"chunk_id": f"{i}#0", "id": i, "source": "trial", "title": t, "url": "", "date": "", "status": "", "text": t}
        for i, t in [("A", "metformin in type 2 diabetes"), ("B", "donepezil for alzheimer disease"),
                     ("C", "apixaban and stroke prevention")]
    ]
    emb = retrieval.HashEmbedder()
    client = QdrantClient(":memory:")
    client.create_collection(config.COLLECTION, vectors_config=models.VectorParams(
        size=emb.dim, distance=models.Distance.COSINE))
    client.upsert(config.COLLECTION, points=[
        models.PointStruct(id=n, vector=emb.encode([c["text"]])[0].tolist(), payload={"chunk_id": c["chunk_id"]})
        for n, c in enumerate(chunks)
    ])
    return retrieval.Retriever(chunks, emb, client)


def test_hybrid_returns_the_right_hit_first():
    hits = make_retriever().hybrid("donepezil alzheimer", limit=2)
    assert hits[0]["id"] == "B"


def test_router():
    assert route("tell me about NCT01234567") == "metadata"
    assert route("what is linked to EGFR") == "graph"
    assert route("metformin dosing") == "hybrid"


# needs a ~400MB download from Hugging Face, which is blocked where this was written,
# so it has never been run. Remove the skip once the model is in your local cache.
def test_medical_synonym_retrieval():
    emb = retrieval.load_embedder("pritamdeka/S-PubMedBert-MS-MARCO")
    q, a, b = emb.encode(["heart attack", "myocardial infarction", "bone fracture"])
    assert q @ a > q @ b
