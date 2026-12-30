"""Chunk trials and abstracts, embed them, load Qdrant and the metadata DB."""
import json
import logging
import re
import uuid

from qdrant_client import models

from api import config, db
from api.services.retrieval import load_embedder, qdrant_client
from scripts.corpus import load_pubmed, load_trials

log = logging.getLogger(__name__)

# "tokens" here are words and punctuation marks, not model tokens. Close enough for sizing.
CHUNK_SIZE = 500
OVERLAP = 80
TOKEN_RE = re.compile(r"\w+|[^\w\s]")


def count_tokens(text: str) -> int:
    return len(TOKEN_RE.findall(text))


def split_long(paragraph: str, size: int, overlap: int) -> list[str]:
    spans = [m.span() for m in TOKEN_RE.finditer(paragraph)]
    pieces = []
    start = 0
    while True:
        window = spans[start : start + size]
        pieces.append(paragraph[window[0][0] : window[-1][1]])
        if start + size >= len(spans):
            return pieces
        start += size - overlap


def tail(text: str, n: int) -> str:
    spans = [m.span() for m in TOKEN_RE.finditer(text)]
    return text[spans[-n][0] :] if len(spans) > n else text


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = OVERLAP) -> list[str]:
    """Pack whole paragraphs up to `size`, carrying `overlap` tokens into the next chunk."""
    pieces = []
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        if not para:
            continue
        if count_tokens(para) > size - overlap:
            pieces.extend(split_long(para, size - overlap, overlap))
        else:
            pieces.append(para)

    chunks, current = [], ""
    for piece in pieces:
        candidate = f"{current}\n\n{piece}" if current else piece
        if current and count_tokens(candidate) > size:
            chunks.append(current)
            current = f"{tail(current, overlap)}\n\n{piece}"
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


def trial_doc(t: dict) -> dict:
    body = "\n\n".join(p for p in [
        t.get("official_title", ""),
        "Conditions: " + ", ".join(t.get("conditions", [])),
        "Interventions: " + ", ".join(t.get("interventions", [])),
        "Status: " + t.get("status", ""),
        t.get("brief_summary", ""),
        t.get("eligibility", ""),
    ] if p)
    # sample records are made up, so they must not link to the real registry
    url = "" if t.get("synthetic") else f"https://clinicaltrials.gov/study/{t['nct_id']}"
    return {"id": t["nct_id"], "source": "trial", "title": t.get("brief_title", ""), "url": url,
            "date": t.get("start_date", ""), "status": t.get("status", ""), "body": body}


def pubmed_doc(p: dict) -> dict:
    return {"id": f"PMID{p['pmid']}", "source": "pubmed", "title": p.get("title", ""),
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{p['pmid']}/", "date": p.get("date", ""),
            "status": "", "body": p.get("abstract", "")}


def main():
    docs = [trial_doc(t) for t in load_trials()] + [pubmed_doc(p) for p in load_pubmed()]
    docs = list({d["id"]: d for d in docs}.values())

    chunks = []
    for doc in docs:
        for n, piece in enumerate(chunk_text(doc["body"])):
            chunks.append({"chunk_id": f"{doc['id']}#{n}", "id": doc["id"], "source": doc["source"],
                           "title": doc["title"], "url": doc["url"], "date": doc["date"],
                           "status": doc["status"], "text": f"{doc['title']}\n\n{piece}"})
    log.info("%d documents, %d chunks", len(docs), len(chunks))
    # print(chunks[0])

    embedder = load_embedder()
    client = qdrant_client()
    if client.collection_exists(config.COLLECTION):
        client.delete_collection(config.COLLECTION)
    client.create_collection(
        config.COLLECTION,
        vectors_config=models.VectorParams(size=embedder.dim, distance=models.Distance.COSINE),
    )
    for start in range(0, len(chunks), 128):
        batch = chunks[start : start + 128]
        vectors = embedder.encode([c["text"] for c in batch])
        client.upsert(config.COLLECTION, points=[
            models.PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, c["chunk_id"])),
                vector=v.tolist(),
                payload={k: c[k] for k in ("chunk_id", "source", "id", "title", "url", "date")},
            )
            for c, v in zip(batch, vectors)
        ])
        if start % 1280 == 0:
            log.info("indexed %d/%d", start + len(batch), len(chunks))

    # local mode prints a traceback at interpreter exit unless closed by hand
    client.close()

    db.replace_documents(docs)
    with open(config.CHUNKS_PATH, "w", encoding="utf-8") as fh:
        for c in chunks:
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")
    config.INDEX_META_PATH.write_text(json.dumps({"embedder": embedder.name, "chunks": len(chunks)}))
    print("done, embedder =", embedder.name)  # leftover debug print, should be log.info


if __name__ == "__main__":
    main()
