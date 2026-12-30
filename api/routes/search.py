from fastapi import APIRouter, HTTPException, Query

from api.models import SearchResponse
from api.services import retrieval

router = APIRouter()


@router.get("/search", response_model=SearchResponse)
def search(q: str = Query(min_length=2), limit: int = Query(5, ge=1, le=20)):
    try:
        retriever = retrieval.get_retriever()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    route, hits = retriever.retrieve(q, limit)
    return {"route": route, "hits": hits}
