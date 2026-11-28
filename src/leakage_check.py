"""Leakage check (event 7). A simple logistic regression for "will this site be slow to activate?"
(slow = consistent cycle time above the 75th percentile of its phase), scored on held-out studies.

With first_patient_in_date (known only AFTER activation) the model looks almost perfect: that is leakage,
the column is excluded. Without it, the honest score is modest: the model is not used for decisions.
This is a check, not a forecasting model (advanced modelling is out of scope for the role).
"""
from pathlib import Path

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "output"
d = pd.read_csv(OUT / "ct_sites.csv", parse_dates=["site_selected_date", "first_patient_in_date", "site_initiation_visit_date"])
d = d.dropna(subset=["days_consistent", "first_patient_in_date", "days_alloc_to_selection"]).copy()
d["slow"] = (d.days_consistent > d.groupby("phase").days_consistent.transform(lambda s: s.quantile(0.75))).astype(int)
d["sites_in_study"] = d.groupby("study_id").site_id.transform("count")
d["selection_month"] = d.site_selected_date.dt.month
d["days_selection_to_fpi"] = (d.first_patient_in_date - d.site_selected_date).dt.days   # leaky: known after activation
base = pd.get_dummies(d[["phase", "country_code"]], drop_first=True).astype(float)
base[["site_prior_studies", "sites_in_study", "selection_month", "days_alloc_to_selection"]] = d[["site_prior_studies", "sites_in_study", "selection_month", "days_alloc_to_selection"]]
tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.3, random_state=42).split(base, d.slow, d.study_id))
rows = []
for name, X in [("without first_patient_in_date (honest)", base),
                ("with first_patient_in_date (leakage)", base.assign(days_selection_to_fpi=d.days_selection_to_fpi))]:
    m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(X.iloc[tr], d.slow.iloc[tr])
    rows.append({"model": name, "auc_held_out_studies": round(roc_auc_score(d.slow.iloc[te], m.predict_proba(X.iloc[te])[:, 1]), 3),
                 "train_sites": len(tr), "test_sites": len(te)})
pd.DataFrame(rows).to_csv(OUT / "leakage_check.csv", index=False)
print("leakage:", [(r["model"][:12], r["auc_held_out_studies"]) for r in rows])
