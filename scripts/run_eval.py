"""Run eval/questions.jsonl against the local index and save eval/last_run.json."""
import json
import logging
import time

from api import config
from api.services import generation, retrieval
from scripts.corpus import read_jsonl

log = logging.getLogger(__name__)

EVAL_DIR = config.ROOT / "eval"


def first_hit_rank(expected: list[str], retrieved: list[str]) -> int | None:
    for rank, doc_id in enumerate(retrieved, start=1):
        if doc_id in expected:
            return rank
    return None


def summarise(results: list[dict]) -> dict:
    labelled = [r for r in results if r["expected_refs"] and not r["should_refuse"]]
    refusals = [r for r in results if r["should_refuse"]]
    answered = [r for r in results if not r["refused"]]
    faithful = [r for r in answered if set(r["cited"]) <= set(r["retrieved"])]

    def ratio(num, den):
        return round(num / den, 3) if den else None

    return {
        "questions": len(results),
        "labelled": len(labelled),
        "hit@1": ratio(sum(r["rank"] == 1 for r in labelled), len(labelled)),
        "hit@5": ratio(sum(r["rank"] is not None and r["rank"] <= 5 for r in labelled), len(labelled)),
        "mrr": ratio(sum(1 / r["rank"] for r in labelled if r["rank"]), len(labelled)),
        "refusal_accuracy": ratio(sum(r["refused"] for r in refusals), len(refusals)),
        # not in the brief, but without it "refuse everything" would look fine
        "false_refusals": sum(r["refused"] for r in results if not r["should_refuse"]),
        # the code filters unknown IDs, so anything under 1.0 here is a bug
        "citation_faithfulness": ratio(len(faithful), len(answered)),
    }


def main():
    retriever = retrieval.get_retriever()
    results = []
    for q in read_jsonl(EVAL_DIR / "questions.jsonl"):
        started = time.time()
        route, hits = retriever.retrieve(q["question"], 5)
        out = generation.answer(q["question"], route, hits, retriever.embedder.kind)
        retrieved = [h["id"] for h in hits]
        refused = not out["citations"]
        rank = first_hit_rank(q["expected_refs"], retrieved)
        if q["should_refuse"]:
            verdict = "hit" if refused else "miss"
        elif not q["expected_refs"]:
            verdict = "unlabelled"
        else:
            verdict = "hit" if rank else "miss"
        log.info("%s %-10s route=%-8s top=%s", q["id"], verdict, route, retrieved[:3])
        results.append({**q, "route": route, "retrieved": retrieved, "cited": [c["id"] for c in out["citations"]],
                        "refused": refused, "rank": rank, "seconds": round(time.time() - started, 2)})

    retriever.client.close()

    summary = summarise(results)
    for key, value in summary.items():
        log.info("%-22s %s", key, "n/a (no labels yet)" if value is None else value)
    (EVAL_DIR / "last_run.json").write_text(
        json.dumps({"embedder": retriever.embedder.name, "summary": summary, "results": results}, indent=2)
    )


if __name__ == "__main__":
    main()
