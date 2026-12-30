# compare chunk settings by hit@5. needs labelled expected_refs, otherwise it prints nothing useful
# run from repo root: python -m experiments.01_chunk_size_test  (yes, -m works with the digit)
from rank_bm25 import BM25Okapi

from api import config
from api.services.retrieval import tokenize
from scripts.build_index import chunk_text, trial_doc, pubmed_doc
from scripts.corpus import load_pubmed, load_trials, read_jsonl

docs = [trial_doc(t) for t in load_trials()] + [pubmed_doc(p) for p in load_pubmed()]
qs = [q for q in read_jsonl(config.ROOT / "eval" / "questions.jsonl") if q["expected_refs"]]
if not qs:
    raise SystemExit("label some questions in eval/questions.jsonl first")

# BM25 only, so it runs in seconds and needs no model
for size, overlap in [(250, 50), (500, 80), (800, 200)]:
    ids, toks = [], []
    for d in docs:
        for c in chunk_text(d["body"], size, overlap):
            ids.append(d["id"])
            toks.append(tokenize(d["title"] + " " + c))
    bm = BM25Okapi(toks)
    hits = 0
    for q in qs:
        s = bm.get_scores(tokenize(q["question"]))
        top = []
        for i in sorted(range(len(s)), key=lambda i: -s[i]):
            if ids[i] not in top:
                top.append(ids[i])
            if len(top) == 5:
                break
        hits += bool(set(top) & set(q["expected_refs"]))
    print(size, overlap, len(ids), "chunks", f"hit@5 {hits}/{len(qs)}")
