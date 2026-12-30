from fastapi import APIRouter, HTTPException

from api.services import graph_service

router = APIRouter()


@router.get("/graph")
def graph_stats():
    g = graph_service.load_graph()
    return {"nodes": g.number_of_nodes(), "edges": g.number_of_edges()}


@router.get("/graph/neighbors")
def graph_neighbors(node: str):
    """node looks like trial:NCT01234567, drug:metformin or condition:asthma"""
    kind, _, name = node.partition(":")
    name = name.upper() if kind == "trial" else name.lower()
    edges = graph_service.neighbors(f"{kind}:{name}")
    if not edges:
        raise HTTPException(status_code=404, detail="node not in graph")
    return {"node": f"{kind}:{name}", "edges": edges[:200]}
