"""esearch + efetch into data/raw/pubmed.jsonl."""
import argparse
import json
import logging
import os
import time
import xml.etree.ElementTree as ET

import requests

from api import config

log = logging.getLogger(__name__)

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
MESH_TERMS = ["Neoplasms", "Diabetes Mellitus, Type 2", "Alzheimer Disease", "Cardiovascular Diseases", "Rare Diseases"]
PER_TERM = 2000
BATCH = 200
DELAY = 0.35  # NCBI allows 3 requests/s without an API key
RETRIES = 3


def request(session, method, endpoint, params):
    if os.getenv("NCBI_API_KEY"):
        params = {**params, "api_key": os.getenv("NCBI_API_KEY")}
    for attempt in range(1, RETRIES + 1):
        time.sleep(DELAY)
        try:
            kwargs = {"data": params} if method == "POST" else {"params": params}
            resp = session.request(method, f"{EUTILS}/{endpoint}", timeout=90, **kwargs)
            resp.raise_for_status()
            return resp
        except requests.RequestException as exc:
            log.warning("%s failed (attempt %d of %d): %s", endpoint, attempt, RETRIES, exc)
            time.sleep(2 * attempt)
    raise RuntimeError(f"{endpoint} kept failing, giving up")


def text_of(node) -> str:
    # itertext because titles and abstracts contain <i>, <sup> and friends
    return "".join(node.itertext()).strip() if node is not None else ""


def parse_efetch(xml_text: bytes | str) -> list[dict]:
    rows = []
    for art in ET.fromstring(xml_text).findall("PubmedArticle"):
        pmid = art.findtext("MedlineCitation/PMID")
        parts = []
        for node in art.findall(".//Abstract/AbstractText"):
            label = node.get("Label")
            parts.append(f"{label}: {text_of(node)}" if label else text_of(node))
        if not pmid or not parts:
            continue
        year = art.findtext(".//JournalIssue/PubDate/Year") or art.findtext(".//JournalIssue/PubDate/MedlineDate", "")[:4]
        # trial registry numbers PubMed already records, used for trial<->paper links
        nct_ids = [n.text for n in art.findall(".//AccessionNumber") if n.text and n.text.startswith("NCT")]
        rows.append({
            "pmid": pmid,
            "title": text_of(art.find(".//ArticleTitle")),
            "abstract": "\n\n".join(parts),
            "date": year,
            "nct_ids": nct_ids,
        })
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-term", type=int, default=PER_TERM)
    args = ap.parse_args()

    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    out_path = config.RAW_DIR / "pubmed.jsonl"
    tmp_path = out_path.with_suffix(".tmp")
    session = requests.Session()
    seen = set()

    with open(tmp_path, "w", encoding="utf-8") as fh:
        for term in MESH_TERMS:
            found = request(session, "GET", "esearch.fcgi", {
                "db": "pubmed", "term": f'"{term}"[MeSH Terms] AND hasabstract',
                "retmax": args.per_term, "retmode": "json", "sort": "pub_date",
            }).json()["esearchresult"]["idlist"]
            ids = [i for i in found if i not in seen]
            kept = 0
            for start in range(0, len(ids), BATCH):
                batch = ids[start : start + BATCH]
                resp = request(session, "POST", "efetch.fcgi", {"db": "pubmed", "id": ",".join(batch), "retmode": "xml"})
                # bytes, so ElementTree reads the encoding from the XML header
                for row in parse_efetch(resp.content):
                    if row["pmid"] in seen:
                        continue
                    seen.add(row["pmid"])
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                    kept += 1
            log.info("%s: %d ids, %d abstracts kept", term, len(found), kept)

    tmp_path.replace(out_path)
    log.info("wrote %d abstracts", len(seen))


if __name__ == "__main__":
    main()
