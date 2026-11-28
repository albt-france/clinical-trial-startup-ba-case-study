"""Run the DuckDB SQL scripts and export result tables to data/output/*.csv.

    python src/run_sql.py            # 01-06
    python src/run_sql.py --tests    # 99_tests.sql (fails if any test fails)
"""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "output"
DB = ROOT / "data" / "clinical_ba.duckdb"
SCRIPTS = ["01_load.sql", "02_quality_checks.sql", "03_cycle_times.sql", "04_decision_patterns.sql", "05_feedback_triage.sql", "06_ctis_landscape.sql"]
EXPORT_PREFIXES = ("dq_", "ct_", "dp_", "fb_", "ctis_", "load_summary")
SKIP = {"ct_sites", "ctis_clean", "fb_with_release", "ctis_trials", "ctis_trial_countries", "ctis_country_decisions"}


def run(files):
    import os
    os.chdir(ROOT)
    con = duckdb.connect(str(DB))
    for f in files:
        con.execute((ROOT / "sql" / f).read_text(encoding="utf-8"))
    return con


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if "--tests" in sys.argv:
        con = run(["99_tests.sql"])
        res = con.execute("SELECT * FROM tests ORDER BY test_id").fetchdf()
        res.to_csv(OUT / "tests_result.csv", index=False)
        failed = res[~res.passed]
        print(f"tests passed: {int(res.passed.sum())}/{len(res)}")
        if len(failed):
            print(failed[["test_id", "test", "observed"]].to_string(index=False))
            sys.exit(1)
        return
    con = run(SCRIPTS)
    names = [r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()]
    n = 0
    for t in sorted(names):
        if t.startswith(EXPORT_PREFIXES) and t not in SKIP:
            con.execute(f"COPY {t} TO '{(OUT / (t + '.csv')).as_posix()}' (HEADER, DELIMITER ',')")
            n += 1
    # site-level table for the notebook and the leakage check (simulated, no patient data)
    con.execute(f"COPY ct_sites TO '{(OUT / 'ct_sites.csv').as_posix()}' (HEADER, DELIMITER ',')")
    print(f"sql ok: {len(SCRIPTS)} scripts, {n} tables exported")


if __name__ == "__main__":
    main()
