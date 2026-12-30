from fastapi import APIRouter, HTTPException

from api.models import AskRequest, AskResponse
from api.services import generation, retrieval

router = APIRouter()


@router.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    try:
        retriever = retrieval.get_retriever()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    question = req.question.strip()
    route, hits = retriever.retrieve(question)
    return generation.answer(question, route, hits, retriever.embedder.kind)
