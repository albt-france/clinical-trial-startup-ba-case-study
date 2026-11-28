"""Simple, explainable triage assistant. It proposes, a person decides.

1. Duplicate candidates: TF-IDF on the short text + cosine similarity, same product and category, received
   within 7 days. Each candidate is shown to the analyst with the similarity score; nothing is merged automatically.
2. Spike detection: words pairs (bigrams) in bug reports whose weekly count jumps far above their usual level
   (surfaces a clustered bug such as one root cause reported 60 times).
3. Suggested priority = impact x urgency (rules written below, readable by the product manager).

No language model is used. Outputs: data/output/triage_*.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parents[1]
SIM, OUT = ROOT / "data" / "simulated", ROOT / "data" / "output"
TRUTH = ROOT / "data" / "_hidden_truth.csv"
THRESHOLD = 0.55          # chosen on the validation in triage_thresholds.csv (precision first: a person reviews each pair)
WINDOW_DAYS = 7

fb = pd.read_csv(SIM / "feedback.csv", parse_dates=["received_date"])
studies = pd.read_csv(SIM / "studies.csv", parse_dates=["planning_start_date"])


# ---------- 1. duplicate candidates ----------
def candidate_pairs(df):
    """Pairs of items in the same product and category, received within 7 days, with similar wording.
    The vectoriser is fitted per group and ignores words used in more than 15% of the group's items
    (greetings, template phrases), so the score is driven by specifics: feature, symptom, study.
    Two items that name different studies are never proposed as duplicates."""
    pairs = []
    for _, g in df.groupby(["product", "category"]):
        idx = g.index.to_numpy()
        vec = TfidfVectorizer(lowercase=True, max_df=0.15 if len(g) >= 40 else 1.0, token_pattern=r"(?u)\b[\w-]+\b")
        S = cosine_similarity(vec.fit_transform(g.text))
        days = g.received_date.to_numpy()
        study = g.text.str.extract(r"(ST\d{3})")[0].to_numpy()
        for a in range(len(idx)):
            for b in range(a + 1, len(idx)):
                gap = abs((days[b] - days[a]) / np.timedelta64(1, "D"))
                if gap > WINDOW_DAYS or S[a, b] < 0.30:
                    continue
                if isinstance(study[a], str) and isinstance(study[b], str) and study[a] != study[b]:
                    continue
                i, j = sorted([idx[a], idx[b]], key=lambda k: (df.received_date[k], df.feedback_id[k]))
                pairs.append((df.feedback_id[i], df.feedback_id[j], round(float(S[a, b]), 3), gap))
    return pd.DataFrame(pairs, columns=["original_id", "candidate_id", "similarity", "days_apart"])


pairs = candidate_pairs(fb)
props = pairs[pairs.similarity >= THRESHOLD].sort_values("similarity", ascending=False)
props = props.drop_duplicates("candidate_id")      # one proposed original per item
props.to_csv(OUT / "triage_duplicate_candidates.csv", index=False)

if TRUTH.exists():                                 # validation against the simulation answer key (local only)
    t = pd.read_csv(TRUTH)
    true_pairs = {frozenset((r.entity_id, r.detail)) for r in t[t.event_id == 2].itertuples()}
    dup_ids = {r.entity_id for r in t[t.event_id == 2].itertuples()}
    rows = []
    for th in [0.35, 0.45, 0.55, 0.65, 0.75, 0.85]:
        p = pairs[pairs.similarity >= th].sort_values("similarity", ascending=False).drop_duplicates("candidate_id")
        hit = sum(frozenset((a, b)) in true_pairs for a, b in zip(p.original_id, p.candidate_id))
        rows.append({"threshold": th, "proposed": len(p), "true_duplicates_found": hit, "precision": round(hit / max(len(p), 1), 3),
                     "recall": round(hit / len(true_pairs), 3)})
    naive = pd.read_csv(OUT / "fb_naive_duplicates.csv")
    nh = sum(frozenset((a, b)) in true_pairs for a, b in zip(naive.original_id, naive.duplicate_id))
    rows.append({"threshold": "naive SQL rule (same user, 5 days)", "proposed": len(naive), "true_duplicates_found": nh,
                 "precision": round(nh / max(len(naive), 1), 3), "recall": round(nh / len(true_pairs), 3)})
    pd.DataFrame(rows).to_csv(OUT / "triage_thresholds.csv", index=False)
    cat = fb.set_index("feedback_id").category
    pc = props.assign(category=props.original_id.map(cat),
                      true_duplicate=[frozenset((a, b)) in true_pairs for a, b in zip(props.original_id, props.candidate_id)])
    pc.groupby("category").agg(proposed=("true_duplicate", "size"), true_duplicates=("true_duplicate", "sum")).assign(
        precision=lambda x: (x.true_duplicates / x.proposed).round(3)).reset_index().to_csv(OUT / "triage_precision_by_category.csv", index=False)

# ---------- 2. spikes in bug vocabulary ----------
bugs = fb[fb.category == "bug"].copy()
bugs["week"] = bugs.received_date.dt.to_period("W").dt.start_time
cv = CountVectorizer(ngram_range=(2, 2), lowercase=True, binary=True, stop_words="english")
B = cv.fit_transform(bugs.text)
terms = cv.get_feature_names_out()
weekly = pd.DataFrame(B.toarray(), columns=terms).groupby(bugs.week.to_numpy()).sum()
weekly = weekly.reindex(pd.date_range(weekly.index.min(), weekly.index.max(), freq="W-MON"), fill_value=0)
base = weekly.rolling(12, min_periods=4).median().shift(1).fillna(0)
spikes = []
for term in terms:
    s = weekly[term]
    for wk in s.index[(s >= 8) & (s >= 5 * (base[term] + 1))]:
        spikes.append({"week": wk.date(), "bigram": term, "items": int(s[wk]), "usual_weekly_level": float(base.loc[wk, term])})
spikes = pd.DataFrame(spikes, columns=["week", "bigram", "items", "usual_weekly_level"])
spikes.to_csv(OUT / "triage_spikes.csv", index=False)
spike_terms = set(spikes.bigram)

# ---------- 3. suggested priority (impact x urgency) ----------
BLOCKING = ["cannot", "error 500", "access denied", "does not load", "never stops", "fails", "no longer sees", "does nothing", "empty"]
ACTION = {"bug": "Bug (after reproduction)", "data_issue": "Data check, then fix or bug", "feature_request": "User story candidate (PM decides)",
          "how_to": "Answer + link to guide", "access": "Access request (service desk)"}
sid = fb.text.str.extract(r"(ST\d{3})")[0]
start = sid.map(studies.set_index("study_id").planning_start_date)
in_startup = ((fb.received_date - start).dt.days.between(0, 240)).fillna(False)


def impact(r, blocking):
    if r.category in ("bug", "access", "data_issue") and (blocking or any(t in r.text.lower() for t in spike_terms)):
        return 3
    return 2 if r.category in ("bug", "data_issue", "access") else 1


blocking = fb.text.str.lower().apply(lambda x: any(w in x for w in BLOCKING))
fb["impact"] = [impact(r, b) for r, b in zip(fb.itertuples(), blocking)]
fb["urgency"] = np.where(fb.category.eq("access") | (in_startup & fb.category.isin(["bug", "data_issue"])), 3,
                         np.where(fb.category.isin(["bug", "data_issue"]), 2, 1))
score = fb.impact * fb.urgency
fb["suggested_priority"] = np.select([score >= 9, score >= 6, score >= 3], [1, 2, 3], 4)
fb["suggested_action"] = fb.category.map(ACTION)
dup = props.set_index("candidate_id")
fb["duplicate_of_candidate"] = fb.feedback_id.map(dup.original_id)
fb["similarity"] = fb.feedback_id.map(dup.similarity)
fb[["feedback_id", "received_date", "product", "category", "reported_severity", "impact", "urgency", "suggested_priority",
    "suggested_action", "duplicate_of_candidate", "similarity"]].to_csv(OUT / "triage_queue.csv", index=False)

sev = pd.crosstab(fb.reported_severity, fb.suggested_priority).reindex(["Critical", "High", "Medium", "Low"])
sev.columns = [f"P{c}" for c in sev.columns]
sev.reset_index().to_csv(OUT / "triage_severity_vs_priority.csv", index=False)
summary = {"items_triaged": len(fb), "duplicate_candidates": len(props), "spike_bigrams": len(spike_terms),
           "p1_items": int((fb.suggested_priority == 1).sum()), "p2_items": int((fb.suggested_priority == 2).sum()),
           "reported_critical": int((fb.reported_severity == "Critical").sum()),
           "reported_critical_kept_p1": int(((fb.reported_severity == "Critical") & (fb.suggested_priority == 1)).sum()),
           "threshold": THRESHOLD}
pd.DataFrame([summary]).to_csv(OUT / "triage_summary.csv", index=False)
print("triage:", summary, "| spikes:", sorted(spike_terms)[:6])
