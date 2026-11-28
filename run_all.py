"""Rebuild everything from the processed public data:  python run_all.py

1. CTIS and holiday fetch (skipped when the processed files exist and the raw cache is absent)
2. simulated product data (seed 42)
3. DuckDB SQL 01-06, duplicate helper, leakage check, Azure Boards CSV
4. SQL tests (99_tests.sql), notebook, dashboard, PDF
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [
    ["src/fetch_ctis.py"], ["src/fetch_holidays.py"], ["src/simulate_product_data.py"], ["src/run_sql.py"],
    ["src/triage_assist.py"], ["src/leakage_check.py"], ["src/build_ado_csv.py"], ["src/run_sql.py", "--tests"],
    ["-m", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace", "notebooks/clinical_ba_case_study.ipynb"],
    ["src/build_dashboard.py"], ["src/build_pdf.py"],
]

for step in STEPS:
    print(">", " ".join(step), flush=True)
    subprocess.run([sys.executable, *step], cwd=ROOT, check=True)
print("done")
