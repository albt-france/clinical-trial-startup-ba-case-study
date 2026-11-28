"""Simulated product data for a fictional mid-size pharmaceutical company's clinical operations product team.

Products (fictional): Country Allocation, Site Selection, Start-Up Tracker.
Entities: studies ST001-ST120, sites S0001-..., users U001-U150. Dates only: no patient data of any kind.
Calibration: countries and sites per study, sites per country and gaps between country decisions are drawn
from the public EU CTIS search data (pharmaceutical-company sponsors); weekends and public holidays move
milestones to the next working day. Duration assumptions: docs/assumptions.md. Seed 42.

Outputs: data/simulated/*.csv and data/_hidden_truth.csv (answer key, never published).
"""
import itertools
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC, SIM = ROOT / "data" / "processed", ROOT / "data" / "simulated"
SIM.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(42)

SNAPSHOT = pd.Timestamp("2026-11-15")
DEF_CHANGE = pd.Timestamp("2025-07-01")      # event 3: "site activated" = contract signed from this date
MIGRATION = pd.Timestamp("2025-03-10")       # event 1: data migration in one country
MIGRATION_COUNTRY = "PL"
OVERRIDE_COUNTRIES = ["IT", "NL"]            # event 5
SLOWDOWN_FROM = pd.Timestamp("2025-10-01")   # event 4: within-phase durations +12% for sites selected after
CODES = {"Spain": "ES", "France": "FR", "Germany": "DE", "Italy": "IT", "Poland": "PL", "Netherlands": "NL",
         "Belgium": "BE", "Czechia": "CZ", "Austria": "AT", "Denmark": "DK", "Sweden": "SE", "Portugal": "PT",
         "Hungary": "HU", "Ireland": "IE", "Finland": "FI", "Greece": "GR"}
PHASE_BASE = {"Phase I": 70, "Phase II": 105, "Phase III": 150}   # median days site selection -> initiation visit
PRODUCTS = ["Country Allocation", "Site Selection", "Start-Up Tracker"]
truth = []


def phase_group(label):
    if label.startswith("Human Pharmacology"):
        return "Phase I"
    if "(Phase II)" in label:
        return "Phase II"
    if "(Phase III)" in label:
        return "Phase III"
    return None


# ---------------- calibration from CTIS (public data) ----------------
ctis = pd.read_csv(PROC / "ctis_trials.csv")
ctis["sponsor"] = ctis.sponsor_type.str.split(",").str[0].str.strip()
ctis["pg"] = ctis.phase.map(phase_group)
pharma = ctis[(ctis.sponsor == "Pharmaceutical company") & ctis.pg.notna()]
tc = pd.read_csv(PROC / "ctis_trial_countries.csv").merge(pharma[["trial_key", "pg"]], on="trial_key")
dec = pd.read_csv(PROC / "ctis_country_decisions.csv", parse_dates=["decision_date"]).merge(pharma[["trial_key", "pg", "n_countries"]], on="trial_key")
dec = dec[dec.n_countries > 1]
dec["gap"] = (dec.decision_date - dec.groupby("trial_key").decision_date.transform("min")).dt.days
N_COUNTRIES = {g: d.n_countries.clip(upper=12).to_numpy() for g, d in pharma.groupby("pg")}
SITES_PER_COUNTRY = {g: d.n_sites.clip(1, 25).to_numpy() for g, d in tc.groupby("pg")}
GAPS = {g: d.loc[(d.gap > 0) & (d.gap <= 180), "gap"].to_numpy() for g, d in dec.groupby("pg")}
cw = tc[tc.country.isin(CODES)].country.value_counts()
COUNTRY_W = (cw / cw.sum()).rename(index=CODES)

hol = pd.read_csv(PROC / "public_holidays.csv", parse_dates=["date"]) if (PROC / "public_holidays.csv").exists() else pd.DataFrame(columns=["country_code", "date"])
HOL = {c: set(d.date) for c, d in hol.groupby("country_code")}


def workday(d, country):
    if pd.isna(d):
        return d
    while d.weekday() >= 5 or d in HOL.get(country, ()):
        d += pd.Timedelta(days=1)
    return d


def days(x):
    return pd.Timedelta(days=int(round(x)))


# ---------------- studies ----------------
starts = pd.to_datetime(np.sort(rng.integers(pd.Timestamp("2023-01-02").value // 10**9,
                                              pd.Timestamp("2026-10-31").value // 10**9, 120)), unit="s").normalize()
studies = []
for i, s0 in enumerate(starts, 1):
    mix = [0.50, 0.38, 0.12] if s0 >= pd.Timestamp("2025-09-01") else [0.12, 0.33, 0.55]
    ph = rng.choice(list(PHASE_BASE), p=mix)
    n_c = int(rng.choice(N_COUNTRIES[ph]))
    countries = list(rng.choice(COUNTRY_W.index, size=min(n_c, len(COUNTRY_W)), replace=False, p=COUNTRY_W.values))
    studies.append({"study_id": f"ST{i:03d}", "phase": ph,
                    "therapeutic_area": rng.choice(["Oncology", "Immunology", "Neurology", "Cardiovascular", "Metabolic", "Infectious disease"]),
                    "planning_start_date": s0.date(), "n_countries_planned": len(countries), "countries": countries})
studies_df = pd.DataFrame(studies)

# ---------------- milestones (study x country x site) ----------------
rows, sid = [], 0
for st in studies:
    s0 = pd.Timestamp(st["planning_start_date"])
    first_sub = rng.uniform(45, 80)
    for k, c in enumerate(st["countries"]):
        alloc = workday(s0 + days(rng.uniform(5, 25)), c)
        gap = 0 if k == 0 else rng.choice(GAPS[st["phase"]])
        approval = workday(s0 + days(first_sub + gap), c)
        for _ in range(int(rng.choice(SITES_PER_COUNTRY[st["phase"]]))):
            sid += 1
            sel = workday(alloc + days(rng.gamma(2.0, 12)), c)
            factor = 1.12 if sel >= SLOWDOWN_FROM else 1.0
            t = PHASE_BASE[st["phase"]] * factor * rng.lognormal(0, 0.22)
            siv = workday(max(sel + days(t), approval + days(rng.uniform(5, 20))), c)
            contract = workday(siv - days(rng.uniform(15, 27)), c)
            contract = max(contract, sel + days(7), workday(approval + days(2), c))
            fpi = workday(siv + days(5 + 0.4 * rng.gamma(2.5, 14)), c)   # first patient in: 1-5 weeks after the visit
            rows.append({"study_id": st["study_id"], "phase": st["phase"], "country_code": c, "site_id": f"S{sid:04d}",
                         "site_prior_studies": int(rng.poisson(3)), "allocation_decision_date": alloc,
                         "site_selected_date": sel, "regulatory_approval_date": approval, "contract_signed_date": contract,
                         "site_initiation_visit_date": siv, "first_patient_in_date": fpi})
ms = pd.DataFrame(rows)
# recorded "site activated" follows the definition in force (event 3)
ms["site_activated_date"] = np.where(ms.contract_signed_date >= DEF_CHANGE, ms.contract_signed_date, ms.site_initiation_visit_date)
ms["site_activated_date"] = pd.to_datetime(ms.site_activated_date)
# event 1: after the migration, part of one country's activation dates were overwritten with an earlier date
mask = (ms.country_code == MIGRATION_COUNTRY) & (ms.site_activated_date >= MIGRATION) & (rng.random(len(ms)) < 0.35)
ms.loc[mask, "site_activated_date"] = [a - days(rng.uniform(8, 40)) for a in ms.loc[mask, "regulatory_approval_date"]]
truth += [{"event_id": 1, "event": "activation before regulatory approval after migration", "entity_id": s, "detail": MIGRATION_COUNTRY} for s in ms.loc[mask, "site_id"]]
# censor anything after the snapshot, then ordinary gaps in data entry
date_cols = [c for c in ms.columns if c.endswith("_date")]
for c in date_cols:
    ms.loc[ms[c] > SNAPSHOT, c] = pd.NaT
for c, p in [("contract_signed_date", 0.025), ("site_initiation_visit_date", 0.015), ("first_patient_in_date", 0.02)]:
    ms.loc[rng.random(len(ms)) < p, c] = pd.NaT
ms.loc[ms.site_initiation_visit_date.isna() & (ms.site_activated_date < DEF_CHANGE), "site_activated_date"] = pd.NaT
for c in date_cols:
    ms[c] = pd.to_datetime(ms[c]).dt.date
ms = ms[["study_id", "phase", "country_code", "site_id", "site_prior_studies", "allocation_decision_date", "site_selected_date",
         "regulatory_approval_date", "contract_signed_date", "site_initiation_visit_date", "site_activated_date", "first_patient_in_date"]]
truth.append({"event_id": 3, "event": "definition change: site activated = contract signed", "entity_id": "definitions_log", "detail": str(DEF_CHANGE.date())})
truth.append({"event_id": 4, "event": "Simpson: overall median down in 2026, up within each phase", "entity_id": "milestones", "detail": f"phase mix shift + x1.12 from {SLOWDOWN_FROM.date()}"})
truth.append({"event_id": 7, "event": "leakage: first_patient_in_date known only after activation", "entity_id": "milestones", "detail": "exclude first_patient_in_date"})

# ---------------- recommendations ----------------
REASONS = ["Investigator availability", "Competing studies at site", "Patient population mismatch", "Previous site performance", "Contract terms"]
rec = []
for (st, c), g in ms.groupby(["study_id", "country_code"]):
    d = pd.Timestamp(g.allocation_decision_date.iloc[0])
    proposed = max(1, len(g) + int(rng.choice([-2, -1, 0, 0, 0, 0, 1, 2])))
    acc = proposed == len(g)
    rec.append({"product": "Country Allocation", "rec_type": "country_allocation", "study_id": st, "country_code": c,
                "site_id": None, "decision_date": d.date(), "tool_proposal": f"{proposed} sites", "user_choice": f"{len(g)} sites",
                "accepted": acc, "override_reason": None if acc else rng.choice(["Enrolment forecast too optimistic", "Budget constraint", "Local regulatory timeline", "Investigator network"])})
    for r in g.itertuples():
        hot = c in OVERRIDE_COUNTRIES
        p_over = 0.46 if hot else 0.13
        over = rng.random() < p_over
        reason = None
        if over:
            reason = "Competing studies at site" if (hot and rng.random() < 0.8) else rng.choice(REASONS)
        rank = 1 if not over else int(rng.integers(2, 6))
        rec.append({"product": "Site Selection", "rec_type": "site_selection", "study_id": st, "country_code": c, "site_id": r.site_id,
                    "decision_date": r.site_selected_date, "tool_proposal": "candidate rank 1", "user_choice": f"candidate rank {rank}",
                    "accepted": not over, "override_reason": reason})
rec = pd.DataFrame(rec)
rec.insert(0, "recommendation_id", [f"R{i:05d}" for i in range(1, len(rec) + 1)])
truth += [{"event_id": 5, "event": "site recommendations overridden >40% with one reason", "entity_id": c, "detail": "Competing studies at site"} for c in OVERRIDE_COUNTRIES]

# ---------------- releases ----------------
rel = []
for p, offset in zip(PRODUCTS, [0, 21, 42]):
    d, minor = pd.Timestamp("2023-03-06") + pd.Timedelta(days=offset), 0
    while d <= pd.Timestamp("2026-10-31"):
        minor += 1
        rel.append({"product": p, "version": f"{1 + (minor - 1) // 6}.{(minor - 1) % 6}", "release_date": d.date()})
        d += pd.Timedelta(days=int(rng.integers(80, 100)))
rel = pd.DataFrame(rel)
bug_rel = rel[(rel["product"] == "Site Selection") & (pd.to_datetime(rel.release_date) >= "2025-09-15")].iloc[0]
rel["notes"] = np.where((rel["product"] == bug_rel["product"]) & (rel.version == bug_rel.version),
                        "New bulk import engine for site lists", "Minor improvements and fixes")
truth.append({"event_id": 6, "event": "clustered bug: Site Selection bulk import", "entity_id": f"Site Selection {bug_rel.version}", "detail": str(bug_rel.release_date)})

# ---------------- definitions log ----------------
defs = pd.DataFrame([
    {"change_id": "D01", "effective_date": "2023-01-01", "milestone": "site_activated", "definition": "Date of the site initiation visit (SIV)", "documented_in": "Start-Up Tracker user guide v1"},
    {"change_id": "D02", "effective_date": "2024-04-01", "milestone": "site_selected", "definition": "Date the site is confirmed in Site Selection (was: date added to shortlist); no change in data, field relabelled", "documented_in": "Release notes Site Selection 1.4"},
    {"change_id": "D03", "effective_date": str(DEF_CHANGE.date()), "milestone": "site_activated", "definition": "Date the site contract is fully signed (was: date of the site initiation visit)", "documented_in": "Operations process update, not in product release notes"},
])

# ---------------- users ----------------
roles = rng.choice(["Study manager", "Country lead", "Site feasibility"], size=150, p=[0.35, 0.40, 0.25])
users = pd.DataFrame({"user_id": [f"U{i:03d}" for i in range(1, 151)], "role": roles,
                      "main_product": [{"Study manager": "Start-Up Tracker", "Country lead": "Country Allocation", "Site feasibility": "Site Selection"}[r] if rng.random() < 0.7 else rng.choice(PRODUCTS) for r in roles]})

# ---------------- feedback (template texts) ----------------
FEAT = {"Country Allocation": ["country ranking", "allocation scenario", "enrolment forecast", "country comparison view", "scenario sharing", "Excel export"],
        "Site Selection": ["site shortlist", "feasibility questionnaire", "site scoring", "map view", "site history panel", "Excel export"],
        "Start-Up Tracker": ["milestone timeline", "regulatory status page", "contract status page", "activation dashboard", "email alerts", "country status report"]}
SYMPTOM = ["the page does not load", "values are blank", "dates are shown one day off", "the export file is empty", "the spinner never stops",
           "the save button does nothing", "filters reset after refresh", "totals do not match the detail rows"]
ACTION = ["open it", "save my changes", "export the data", "filter by country", "refresh the view", "switch study"]
TASK = ["copy a scenario to another study", "change the planned number of sites", "add a site that is not in the list", "see who changed a milestone",
        "export the timeline", "reset a filter", "share a view with my country team", "record a contract amendment"]
WISH = ["show the reason for each recommendation", "keep my filters between sessions", "export to PowerPoint", "flag sites with competing studies",
        "compare two scenarios side by side", "send a weekly summary by email", "show holidays in the timeline", "allow comments on a milestone"]
MILESTONE = ["regulatory approval", "contract signed", "site activated", "site initiation visit", "site selected"]
DATA_ISSUE = ["it is later than the approval letter", "it is missing", "it changed without anyone editing it", "it is before the selection date", "it differs from the country report"]
TPL = {
    "bug": ["{product}: {feature} - {symptom} when I {action} ({study}).",
            "Error in the {feature} of {product} for {study}: {symptom}.",
            "When I {action} in {product} ({feature}, {study}), {symptom}.",
            "Hi, {feature} is not working for {study} in {product}: {symptom}. Can you check?"],
    "how_to": ["How do I {task} in {product}?", "Quick question on {product}: how can I {task}?",
               "Where in {product} can I {task}? I looked in the {feature}.", "Is there a way to {task} in {product}?"],
    "feature_request": ["Request for {product}: could the {feature} {wish}?", "It would help a lot if {product} could {wish} in the {feature}.",
                        "Suggestion ({product}): {wish} in the {feature}.", "Could you add an option to {wish} ({product}, {feature})?"],
    "data_issue": ["{study} {country}: the {milestone} date in {product} looks wrong, {issue}.",
                   "Data question for {study} ({country}): {milestone} date - {issue} ({product}).",
                   "In {product}, the {milestone} date for {study} in {country} - {issue}.",
                   "Please check {study} / {country} in {product}: {milestone} date, {issue}."],
    "access": ["I cannot open {product} since this morning, access denied for {study}.", "Please give me access to {study} in {product}, I am the new {role}.",
               "{product}: my account no longer sees {study}.", "Access request: {product}, {study}, role {role}."],
}
CAT_W = {"bug": 0.24, "how_to": 0.28, "feature_request": 0.22, "data_issue": 0.14, "access": 0.12}
SEV = {"bug": [0.15, 0.35, 0.35, 0.15], "how_to": [0.02, 0.08, 0.45, 0.45], "feature_request": [0.02, 0.13, 0.45, 0.40],
       "data_issue": [0.08, 0.32, 0.45, 0.15], "access": [0.20, 0.40, 0.30, 0.10]}
study_ids, ccodes = studies_df.study_id.tolist(), list(COUNTRY_W.index)


def new_slots(product):
    return {"product": product, "feature": rng.choice(FEAT[product]), "symptom": rng.choice(SYMPTOM), "action": rng.choice(ACTION),
            "task": rng.choice(TASK), "wish": rng.choice(WISH), "milestone": rng.choice(MILESTONE), "issue": rng.choice(DATA_ISSUE),
            "study": rng.choice(study_ids), "country": rng.choice(ccodes), "role": rng.choice(["study manager", "country lead", "site feasibility lead"])}


def item(date, product, cat, slots, user, channel, tpl_idx=None):
    t = TPL[cat][rng.integers(len(TPL[cat])) if tpl_idx is None else tpl_idx]
    return {"received_date": date, "channel": channel, "product": product, "user_id": user, "text": t.format(**slots),
            "category": cat, "reported_severity": rng.choice(["Critical", "High", "Medium", "Low"], p=SEV[cat]), "slots_": slots, "tpl_": t}


fb = []
start, end = pd.Timestamp("2023-03-01"), pd.Timestamp("2026-10-31")
span = (end - start).days
n_base = 3400 - 60 - 380            # originals = 3,400 (base + 60 clustered bug + 380 post-release how-to)
for _ in range(n_base):
    d = start + days(rng.uniform(0, span))
    u = users.sample(1, random_state=int(rng.integers(1e9))).iloc[0]
    p = u.main_product if rng.random() < 0.75 else rng.choice(PRODUCTS)
    cat = rng.choice(list(CAT_W), p=list(CAT_W.values()))
    fb.append(item(d, p, cat, new_slots(p), u.user_id, rng.choice(["Portal", "Email", "Meeting"], p=[0.55, 0.35, 0.10])))
# event 8: how-to questions in the 14 days after each release
rel_dates = [(r.product, pd.Timestamp(r.release_date)) for r in rel.itertuples() if pd.Timestamp(r.release_date) < end - pd.Timedelta(days=14)]
for k in range(380):
    p, rd = rel_dates[k % len(rel_dates)]
    d = rd + days(rng.uniform(0, 14))
    fb.append(item(d, p, "how_to", new_slots(p), rng.choice(users.user_id), rng.choice(["Portal", "Email", "Meeting"], p=[0.55, 0.35, 0.10])))
truth.append({"event_id": 8, "event": "false signal: how-to spike 2 weeks after each release", "entity_id": "feedback", "detail": "380 extra how-to items, no bug increase"})
# event 6: clustered bug after the Site Selection bulk import release
BULK = ["Bulk import in Site Selection fails for {study}: {err}.", "Site Selection bulk import: {err} ({study}).",
        "Cannot upload my site list for {study} with the new bulk import, {err}.", "Since the update, bulk import of sites {err} for {study}."]
ERR = ["timeout after a few minutes", "columns are shifted after upload", "duplicate sites are created", "error 500 with files over 200 rows", "only the first 200 rows are imported"]
bd = pd.Timestamp(bug_rel.release_date)
for _ in range(60):
    d = bd + days(rng.gamma(2.0, 4.0))
    s = new_slots("Site Selection")
    s["err"] = rng.choice(ERR)
    it = item(d, "Site Selection", "bug", s, rng.choice(users[users.role == "Site feasibility"].user_id), rng.choice(["Portal", "Email"]))
    it["text"] = rng.choice(BULK).format(**s)
    it["is_bulk"] = True
    fb.append(it)
fb = pd.DataFrame(fb).sort_values("received_date").reset_index(drop=True)
# event 2: 600 duplicates (15% of 4,000): same problem sent through another channel, re-worded, within 0-5 days
dup_src = fb.sample(600, random_state=7).index
dups = []
for i in dup_src:
    o = fb.loc[i]
    if o.get("is_bulk") is True:
        txt = f"Re-sending by {'e-mail' if o.channel == 'Portal' else 'portal'}: {o.text}"
    else:
        alt = [t for t in TPL[o.category] if t != o["tpl_"]]
        txt = rng.choice(alt).format(**o["slots_"])
    dups.append({**o.to_dict(), "received_date": o.received_date + days(rng.uniform(0, 5)), "text": txt,
                 "channel": "Email" if o.channel == "Portal" else "Portal",
                 "user_id": o.user_id if rng.random() < 0.6 else rng.choice(users.user_id), "dup_of_": i})
fb = pd.concat([fb, pd.DataFrame(dups)], ignore_index=True)
fb["received_date"] = pd.to_datetime(fb.received_date).dt.normalize()
fb = fb.sort_values(["received_date", "channel"]).reset_index()
fb["feedback_id"] = [f"F{i:04d}" for i in range(1, len(fb) + 1)]
idmap = dict(zip(fb["index"], fb.feedback_id))
truth += [{"event_id": 2, "event": "duplicate feedback (other channel)", "entity_id": r.feedback_id, "detail": idmap[r.dup_of_]} for r in fb[fb.dup_of_.notna()].itertuples()]
truth += [{"event_id": 6, "event": "clustered bug item", "entity_id": r.feedback_id, "detail": "bulk import"} for r in fb[fb.get("is_bulk") == True].itertuples()]
# handling as it happened (before the BA): each item handled on its own
resp = {"bug": (2, 6), "how_to": (1, 4), "feature_request": (3, 10), "data_issue": (2, 7), "access": (1, 3)}
close = {"bug": 25, "how_to": 3, "feature_request": 45, "data_issue": 12, "access": 2}
STATUS = {"bug": ["Converted to bug", "Closed - cannot reproduce"], "how_to": ["Answered"], "feature_request": ["Converted to user story", "Declined", "Parked"],
          "data_issue": ["Data corrected", "Converted to bug"], "access": ["Access granted"]}
fb["first_response_date"] = [d + days(rng.gamma(*resp[c]) * 0.5) for d, c in zip(fb.received_date, fb.category)]
fb["resolution_date"] = [r + days(rng.exponential(close[c])) for r, c in zip(fb.first_response_date, fb.category)]
fb["status"] = [rng.choice(STATUS[c]) for c in fb.category]
openm = fb.resolution_date > SNAPSHOT
fb.loc[openm, "status"], fb.loc[openm, "resolution_date"] = "Open", pd.NaT
fb.loc[fb.first_response_date > SNAPSHOT, "first_response_date"] = pd.NaT
for c in ["received_date", "first_response_date", "resolution_date"]:
    fb[c] = pd.to_datetime(fb[c]).dt.date
fb = fb[["feedback_id", "received_date", "channel", "product", "user_id", "text", "category", "reported_severity", "status", "first_response_date", "resolution_date"]]

# ---------------- write ----------------
studies_df.drop(columns="countries").to_csv(SIM / "studies.csv", index=False)
ms.to_csv(SIM / "milestones.csv", index=False)
rec.to_csv(SIM / "recommendations.csv", index=False)
fb.to_csv(SIM / "feedback.csv", index=False)
rel.to_csv(SIM / "releases.csv", index=False)
defs.to_csv(SIM / "definitions_log.csv", index=False)
users.to_csv(SIM / "users.csv", index=False)
pd.DataFrame(truth).to_csv(ROOT / "data" / "_hidden_truth.csv", index=False)
print(f"studies={len(studies_df)} sites={len(ms)} recommendations={len(rec)} feedback={len(fb)} releases={len(rel)} truth_rows={len(truth)}")
