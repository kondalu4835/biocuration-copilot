from api.services import generation


def hit(text, score=0.9):
    return {"id": "NCT99000001", "source": "trial", "title": "t", "url": "", "text": text, "dense_score": score}


def test_refuses_on_empty_context():
    assert generation.answer("does aspirin help?", "hybrid", [], "hash") == generation.REFUSAL


def test_refuses_when_model_cites_something_not_retrieved(monkeypatch):
    fake = {"answer": "yes", "citations": [{"id": "NCT00000000"}], "confidence": "high"}
    monkeypatch.setattr(generation, "llm_reply", lambda q, h: fake)
    out = generation.answer("metformin diabetes", "hybrid", [hit("metformin diabetes")], "hash")
    assert out["citations"] == [] and out["confidence"] == "low"
