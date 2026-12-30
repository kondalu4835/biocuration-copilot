import json
import logging
import re
from pathlib import Path

import networkx as nx

from api import config

log = logging.getLogger(__name__)

_cache: tuple[float, nx.MultiDiGraph] | None = None


def load_graph(path: Path | None = None) -> nx.MultiDiGraph:
    global _cache
    path = path or config.GRAPH_PATH
    if not path.exists():
        log.warning("no graph file at %s, run `make graph`", path)
        return nx.MultiDiGraph()
    mtime = path.stat().st_mtime
    if _cache and _cache[0] == mtime:
        return _cache[1]
    g = nx.MultiDiGraph()
    for s, r, o in json.loads(path.read_text(encoding="utf-8"))["triples"]:
        g.add_edge(s, o, relation=r)
    _cache = (mtime, g)
    return g


def neighbors(node: str, g: nx.MultiDiGraph | None = None) -> list[dict]:
    g = load_graph() if g is None else g
    if node not in g:
        return []
    out = [{"subject": node, "relation": d["relation"], "object": o} for _, o, d in g.out_edges(node, data=True)]
    out += [{"subject": s, "relation": d["relation"], "object": node} for s, _, d in g.in_edges(node, data=True)]
    return out


def find_entities(question: str, g: nx.MultiDiGraph) -> list[str]:
    """Entity nodes whose name appears as whole words in the question."""
    lowered = question.lower()
    found = []
    for node in g.nodes:
        kind, _, name = node.partition(":")
        if kind in ("trial", "pmid") or len(name) < 3:
            continue
        if re.search(rf"\b{re.escape(name)}\b", lowered):
            found.append(node)
    return found


def related_trials(question: str, limit: int = 10) -> list[str]:
    """Walk entity -> trial, then one more hop through shared conditions/drugs.

    Trials touching a named entity directly rank above second-hop ones.
    """
    g = load_graph()
    scores: dict[str, float] = {}
    for entity in find_entities(question, g):
        direct = {s for s in g.predecessors(entity) if s.startswith("trial:")}
        for t in direct:
            scores[t] = scores.get(t, 0) + 1.0
        for t in direct:
            for other in g.successors(t):
                for t2 in g.predecessors(other):
                    if t2.startswith("trial:") and t2 not in direct:
                        # magic number: a second hop is worth a tenth of a direct link
                        scores[t2] = scores.get(t2, 0) + 0.1
    ranked = sorted(scores, key=lambda k: (-scores[k], k))
    return [t.split(":", 1)[1] for t in ranked[:limit]]
