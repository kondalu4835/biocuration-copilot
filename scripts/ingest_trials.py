"""Pull studies from the ClinicalTrials.gov v2 API into data/raw/trials.jsonl."""
import argparse
import json
import logging
import time

import requests

from api import config

log = logging.getLogger(__name__)

BASE = "https://clinicaltrials.gov/api/v2/studies"
# query -> how many to pull. roughly 5k total
CONDITIONS = {
    "cancer": 1500,
    "diabetes": 1000,
    "alzheimer disease": 700,
    "cardiovascular diseases": 1100,
    "rare diseases": 700,
}
RETRIES = 3


def parse_study(study: dict) -> dict | None:
    proto = study.get("protocolSection") or {}
    ident = proto.get("identificationModule") or {}
    nct_id = ident.get("nctId")
    if not nct_id:
        return None
    status = proto.get("statusModule") or {}
    arms = proto.get("armsInterventionsModule") or {}
    return {
        "nct_id": nct_id,
        "brief_title": ident.get("briefTitle", ""),
        "official_title": ident.get("officialTitle", ""),
        "conditions": (proto.get("conditionsModule") or {}).get("conditions") or [],
        "interventions": [i["name"] for i in arms.get("interventions") or [] if i.get("name")],
        "brief_summary": (proto.get("descriptionModule") or {}).get("briefSummary", ""),
        "eligibility": (proto.get("eligibilityModule") or {}).get("eligibilityCriteria", ""),
        "status": status.get("overallStatus", ""),
        "start_date": (status.get("startDateStruct") or {}).get("date", ""),
    }


def fetch_page(session, params):
    for attempt in range(1, RETRIES + 1):
        try:
            resp = session.get(BASE, params=params, timeout=60)
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError) as exc:
            log.warning("trials page failed (attempt %d of %d): %s", attempt, RETRIES, exc)
            time.sleep(3 * attempt)
    raise RuntimeError("ClinicalTrials.gov did not answer, giving up")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=float, default=1.0, help="0.1 pulls about 500 studies")
    args = ap.parse_args()

    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    out_path = config.RAW_DIR / "trials.jsonl"
    tmp_path = out_path.with_suffix(".tmp")
    seen = set()
    dupes = 0
    session = requests.Session()
    started = time.time()

    with open(tmp_path, "w", encoding="utf-8") as fh:
        for cond, target in CONDITIONS.items():
            target = int(target * args.scale)
            got = 0
            token = None
            while got < target:
                params = {"query.cond": cond, "pageSize": 100}
                if token:
                    params["pageToken"] = token
                data = fetch_page(session, params)
                for study in data.get("studies", []):
                    row = parse_study(study)
                    if row is None:
                        continue
                    if row["nct_id"] in seen:
                        dupes += 1
                        continue
                    seen.add(row["nct_id"])
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                    got += 1
                    if got >= target:
                        break
                token = data.get("nextPageToken")
                if not token:
                    break
                time.sleep(0.2)
            log.info("%s: %d studies", cond, got)

    # only replace the old file once the whole pull worked
    tmp_path.replace(out_path)
    log.info("wrote %d studies (%d duplicates skipped) in %.0fs", len(seen), dupes, time.time() - started)


if __name__ == "__main__":
    main()
