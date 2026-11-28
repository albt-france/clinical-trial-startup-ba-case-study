"""Fetch the public EU CTIS trial search results (search endpoint only).

Polite collection: 1 request per second at most, 50 pages at most (5,000 trials),
local cache in data/raw/, neutral User-Agent, no retries around 403/429.
Only aggregate-friendly fields are kept in data/processed/ (no sponsor names,
no contacts, no people).
"""
import ast
import json
import re
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "ctis"
OUT = ROOT / "data" / "processed" / "ctis_trials.csv"
URL = "https://euclinicaltrials.eu/ctis-public-api/search"
HEADERS = {"Content-Type": "application/json", "User-Agent": "clinical-ba-case-study/1.0"}
MAX_PAGES = 50
PAGE_SIZE = 100


def fetch_pages():
    RAW.mkdir(parents=True, exist_ok=True)
    for page in range(1, MAX_PAGES + 1):
        cache = RAW / f"page_{page:02d}.json"
        if cache.exists():
            continue
        body = {"pagination": {"page": page, "size": PAGE_SIZE},
                "sort": {"property": "decisionDate", "direction": "DESC"},
                "searchCriteria": {}}
        r = requests.post(URL, headers=HEADERS, json=body, timeout=60)
        if r.status_code != 200:
            print(f"page {page}: HTTP {r.status_code} - stop (no workaround)")
            break
        cache.write_text(r.text, encoding="utf-8")
        time.sleep(1.1)


def parse_countries(value):
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    if isinstance(value, str):
        try:
            value = ast.literal_eval(value)
        except (ValueError, SyntaxError):
            value = [value]
    out = []
    for item in value:
        name, _, n = str(item).rpartition(":")
        try:
            out.append((name.strip(), int(n)))
        except ValueError:
            out.append((str(item).strip(), None))
    return out


def parse_decisions(value):
    """'FR: 26/11/2026, DE: 20/11/2026' or list -> {code: date}."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return {}
    text = ", ".join(value) if isinstance(value, list) else str(value)
    found = re.findall(r"([A-Z]{2,3})\s*:\s*(\d{2}/\d{2}/\d{4})", text)
    return {c: pd.to_datetime(d, format="%d/%m/%Y") for c, d in found}


def first_area(value):
    if isinstance(value, list) and value:
        value = value[0]
    if not value:
        return None
    text = re.sub(r"\s*\[[^\]]*\]", "", str(value))  # drop MeSH codes
    return text.split(" - ")[-1].strip() or None


def process():
    rows, crow, drow = [], [], []
    for f in sorted(RAW.glob("page_*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        for t in data.get("data", []):
            ct = t.get("ctNumber")
            countries = parse_countries(t.get("trialCountries"))
            decisions = parse_decisions(t.get("decisionDate"))
            phase = re.sub(r"\s+", " ", str(t.get("trialPhase") or "Unknown")).strip()
            overall = t.get("decisionDateOverall")
            rows.append({
                "ct_number": ct,
                "status": t.get("ctStatus"),
                "phase": phase,
                "sponsor_type": t.get("sponsorType"),
                "n_countries": len(countries),
                "n_sites": sum(n for _, n in countries if n is not None),
                "decision_date_overall": pd.to_datetime(overall, format="%d/%m/%Y", errors="coerce") if overall else pd.NaT,
                "n_country_decisions": len(decisions),
                "first_country_decision": min(decisions.values()) if decisions else pd.NaT,
                "last_country_decision": max(decisions.values()) if decisions else pd.NaT,
                "total_enrolled": t.get("totalNumberEnrolled"),
                "therapeutic_area": first_area(t.get("therapeuticAreas")),
            })
            for name, n in countries:
                crow.append({"ct_number": ct, "country": name, "n_sites": n})
            for code, d in decisions.items():
                drow.append({"ct_number": ct, "country_code": code, "decision_date": d})
    df = pd.DataFrame(rows).drop_duplicates("ct_number")
    # public trial numbers are replaced by a neutral key: the published files cannot be joined back to a sponsor
    key = {ct: f"T{i:05d}" for i, ct in enumerate(df.ct_number, 1)}
    df["ct_number"] = df.ct_number.map(key)
    df = df.rename(columns={"ct_number": "trial_key"})
    crow = [{**r, "ct_number": key.get(r["ct_number"])} for r in crow]
    drow = [{**r, "ct_number": key.get(r["ct_number"])} for r in drow]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    pd.DataFrame(crow).rename(columns={"ct_number": "trial_key"}).drop_duplicates().to_csv(OUT.with_name("ctis_trial_countries.csv"), index=False)
    pd.DataFrame(drow).rename(columns={"ct_number": "trial_key"}).drop_duplicates().to_csv(OUT.with_name("ctis_country_decisions.csv"), index=False)
    print(f"trials={len(df)} countries_rows={len(crow)} decisions_rows={len(drow)}")


if __name__ == "__main__":
    if OUT.exists() and not RAW.exists():
        print("processed CTIS files present, raw cache absent: kept as published (extraction 2026-11-28)")
    else:
        fetch_pages()
        process()
