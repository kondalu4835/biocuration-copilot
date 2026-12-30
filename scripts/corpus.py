"""Shared reading of the JSONL files, used by the index and graph builds."""
import json
import logging

from api import config

log = logging.getLogger(__name__)


def read_jsonl(path) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, start=1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                log.warning("%s line %d is not valid JSON, skipped", path, n)
    return rows


def load_trials() -> list[dict]:
    raw = config.RAW_DIR / "trials.jsonl"
    path = raw if raw.exists() else config.SAMPLES_DIR / "trials_sample.jsonl"
    log.info("trials from %s", path)
    return read_jsonl(path)


def load_pubmed() -> list[dict]:
    raw = config.RAW_DIR / "pubmed.jsonl"
    if not raw.exists():
        log.warning("no pubmed.jsonl, building without abstracts")
        return []
    return read_jsonl(raw)
