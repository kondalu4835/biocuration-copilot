import json
import logging
import re
from pathlib import Path

import requests

from api import config
from api.services.retrieval import content_terms

log = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "answer.txt"
REFUSAL = {"answer": "I don't have enough evidence to answer that.", "citations": [], "confidence": "low"}


def refusal() -> dict:
    return {**REFUSAL, "citations": []}


def has_enough_evidence(question: str, route: str, hits: list[dict], embed_kind: str) -> bool:
    if not hits:
        return False
    if route in ("metadata", "graph"):
        # exact ID match or an explicit edge in the graph, similarity is meaningless here
        return True
    if max(h["dense_score"] for h in hits) < config.MIN_DENSE_SCORE[embed_kind]:
        return False
    wanted = content_terms(question)
    if not wanted:
        return False
    best = max(len(wanted & content_terms(h["text"])) / len(wanted) for h in hits[:3])
    return best >= config.MIN_TERM_OVERLAP


def stub_generate(hits: list[dict]) -> dict:
    """No LLM: quote the top records back and say that is what this is."""
    lines = [f"{h['title']} ({h['id']}, {h.get('status') or h['source']})" for h in hits[:3]]
    return {
        "answer": "Retrieval only, no language model configured. Closest records: " + "; ".join(lines),
        "citations": [{"id": h["id"]} for h in hits[:3]],
        "confidence": "low",
    }


def build_prompt(question: str, hits: list[dict]) -> str:
    evidence = "\n\n".join(f"[{h['id']}] {h['title']}\n{h['text'][:2000]}" for h in hits)
    template = PROMPT_PATH.read_text(encoding="utf-8")
    # not str.format, the template has literal braces in it
    return template.replace("{evidence}", evidence).replace("{question}", question)


def call_llm(base_url: str, key: str, model: str, prompt: str) -> str:
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    resp = requests.post(
        f"{base_url.rstrip('/')}/chat/completions",
        headers=headers,
        json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0},
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def parse_reply(raw: str) -> dict | None:
    # small local models like to wrap JSON in prose or code fences
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def ollama_model() -> str | None:
    """Return a model name if Ollama is up and has one."""
    try:
        resp = requests.get(f"{config.OLLAMA_BASE_URL.rstrip('/')}/models", timeout=2)
        resp.raise_for_status()
        names = [m["id"] for m in resp.json().get("data") or []]
    except (requests.RequestException, ValueError, KeyError):
        return None
    if config.MODEL_NAME in names:
        return config.MODEL_NAME
    return names[0] if names else None


def llm_reply(question: str, hits: list[dict]) -> dict | None:
    if config.OPENAI_API_KEY and config.MODEL_NAME:
        target = (config.OPENAI_BASE_URL, config.OPENAI_API_KEY, config.MODEL_NAME)
    else:
        model = ollama_model()
        if not model:
            return stub_generate(hits)
        target = (config.OLLAMA_BASE_URL, "", model)
    prompt = build_prompt(question, hits)
    for attempt in range(1, 3):
        try:
            return parse_reply(call_llm(*target, prompt))
        except (requests.RequestException, KeyError, ValueError) as exc:
            log.error("LLM call failed (attempt %d of 2): %s", attempt, exc)
    return stub_generate(hits)


def answer(question: str, route: str, hits: list[dict], embed_kind: str) -> dict:
    if not has_enough_evidence(question, route, hits, embed_kind):
        return refusal()
    reply = llm_reply(question, hits)
    if not reply:
        return refusal()

    # only keep citations that point at something we actually retrieved
    by_id = {h["id"]: h for h in hits}
    citations, used = [], set()
    for c in reply.get("citations") or []:
        cid = c.get("id") if isinstance(c, dict) else c
        if isinstance(cid, str) and cid in by_id and cid not in used:
            used.add(cid)
            citations.append({"id": cid, "source": by_id[cid]["source"], "url": by_id[cid]["url"]})
    if not citations or not reply.get("answer"):
        return refusal()
    confidence = reply.get("confidence")
    if confidence not in ("high", "medium", "low"):
        confidence = "low"
    return {"answer": str(reply["answer"]), "citations": citations, "confidence": confidence}
