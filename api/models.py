from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


class Citation(BaseModel):
    id: str
    source: str
    url: str


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    confidence: str


class Hit(BaseModel):
    id: str
    source: str
    title: str
    url: str
    date: str
    text: str
    score: float


class SearchResponse(BaseModel):
    route: str
    hits: list[Hit]
