"""Build data/graph.json: trial->condition, trial->drug, trial->gene, trial->PMID."""
import json
import logging
import re

from api import config
from scripts.corpus import load_pubmed, load_trials

log = logging.getLogger(__name__)

RELATION = {"disease": "has_condition", "drug": "has_intervention", "gene": "mentions_gene"}
NCT_RE = re.compile(r"\bNCT\d{8}\b")
# gene symbols that are case sensitive on purpose ("MET" vs "met")
CASE_SENSITIVE = {"gene"}


def load_dictionary() -> list[tuple[str, str, re.Pattern]]:
    entries = json.loads((config.DATA_DIR / "dicts" / "entities.json").read_text(encoding="utf-8"))
    compiled = []
    for e in entries:
        names = [e["name"]] + e.get("synonyms", [])
        flags = 0 if e["type"] in CASE_SENSITIVE else re.IGNORECASE
        pattern = re.compile(r"\b(?:" + "|".join(re.escape(n) for n in names) + r")\b", flags)
        compiled.append((e["name"].lower(), e["type"], pattern))
    return compiled


def load_scispacy():
    try:
        import spacy

        return spacy.load("en_core_sci_sm")
    except (ImportError, OSError):
        log.info("scispaCy model not installed, using dictionary matching only")
        return None


def extract(text: str, dictionary, nlp=None) -> set[tuple[str, str]]:
    """Return (type, canonical name) pairs.

    en_core_sci_sm finds spans but does not say whether they are a drug or a disease,
    so the dictionary still does the typing. With scispaCy we only match inside spans.
    """
    if nlp is not None:
        text = " ; ".join(ent.text for ent in nlp(text).ents)
    return {(kind, name) for name, kind, pattern in dictionary if pattern.search(text)}


def normalise(name: str) -> str:
    return re.sub(r"\s+", " ", name).strip().lower()


def trial_triples(t: dict, dictionary, nlp=None) -> list[tuple[str, str, str]]:
    node = f"trial:{t['nct_id']}"
    triples = []
    # the structured fields are already curated, take them as they are
    for c in t.get("conditions", []):
        triples.append((node, "has_condition", f"condition:{normalise(c)}"))
    for i in t.get("interventions", []):
        triples.append((node, "has_intervention", f"drug:{normalise(i)}"))
    # then dictionary hits, so "Type 2 Diabetes Mellitus" also links to "type 2 diabetes"
    text = " . ".join([t.get("brief_title", "")] + t.get("conditions", []) + t.get("interventions", []))
    prefix = {"disease": "condition", "drug": "drug", "gene": "gene"}
    for kind, name in extract(text, dictionary, nlp):
        triples.append((node, RELATION[kind], f"{prefix[kind]}:{name}"))
    return triples


def pubmed_links(papers: list[dict], trial_ids: set[str]) -> list[tuple[str, str, str]]:
    triples = []
    for p in papers:
        cited = set(p.get("nct_ids", [])) | set(NCT_RE.findall(p.get("abstract", "")))
        for nct in cited & trial_ids:
            triples.append((f"trial:{nct}", "has_publication", f"pmid:{p['pmid']}"))
    return triples


def main():
    dictionary = load_dictionary()
    nlp = load_scispacy()
    trials = load_trials()
    triples = set()
    for t in trials:
        triples.update(trial_triples(t, dictionary, nlp))
    links = pubmed_links(load_pubmed(), {t["nct_id"] for t in trials})
    triples.update(links)
    config.GRAPH_PATH.write_text(json.dumps({"triples": sorted(triples)}), encoding="utf-8")
    log.info("%d trials, %d triples, %d trial-paper links", len(trials), len(triples), len(links))


if __name__ == "__main__":
    main()
