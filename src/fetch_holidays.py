"""Public holidays (Nager.Date public API) for the countries used in the simulation.

1 request per second, local cache in data/raw/holidays/, neutral User-Agent.
If the API does not answer, the simulation falls back to weekends only (logged).
"""
import json
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "holidays"
OUT = ROOT / "data" / "processed" / "public_holidays.csv"
COUNTRIES = ["DE", "FR", "NL", "ES", "IT", "BE", "PL", "AT", "DK", "SE", "CZ", "PT", "HU", "IE", "FI", "GR"]
YEARS = range(2023, 2028)
HEADERS = {"User-Agent": "clinical-ba-case-study/1.0"}


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    rows = []
    for c in COUNTRIES:
        for y in YEARS:
            f = RAW / f"{c}_{y}.json"
            if not f.exists():
                try:
                    r = requests.get(f"https://date.nager.at/api/v3/PublicHolidays/{y}/{c}", headers=HEADERS, timeout=30)
                except requests.RequestException as e:
                    print("holidays unavailable:", e)
                    break
                if r.status_code != 200:
                    print(f"{c} {y}: HTTP {r.status_code} - skipped")
                    continue
                f.write_text(r.text, encoding="utf-8")
                time.sleep(1.1)
            for h in json.loads(f.read_text(encoding="utf-8")):
                if h.get("global", True):
                    rows.append({"country_code": c, "date": h["date"]})
    df = pd.DataFrame(rows).drop_duplicates()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"holidays rows={len(df)} countries={df.country_code.nunique() if len(df) else 0}")


if __name__ == "__main__":
    if OUT.exists() and not RAW.exists():
        print("processed holidays present, raw cache absent: kept as published")
    else:
        main()
