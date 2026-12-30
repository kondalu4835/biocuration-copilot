import re

NCT_RE = re.compile(r"\bNCT\d{8}\b", re.IGNORECASE)
PMID_RE = re.compile(r"\bPMID:?\s*(\d{4,9})\b", re.IGNORECASE)
GRAPH_WORDS = ("related to", "linked to", "pathway")


def extract_ids(question: str) -> list[str]:
    ids = [m.upper() for m in NCT_RE.findall(question)]
    ids += [f"PMID{m}" for m in PMID_RE.findall(question)]
    return ids


def route(question: str) -> str:
    lowered = question.lower()
    if extract_ids(question):
        return "metadata"
    elif any(w in lowered for w in GRAPH_WORDS):
        return "graph"
    else:
        return "hybrid"
