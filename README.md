# From user feedback to evidence: a business analyst's first quarter on three clinical-trial planning products

**[Read the report (PDF)](https://albt-france.github.io/clinical-trial-startup-ba-case-study/report/clinical-ba-case-study.pdf) · [Open the interactive dashboard](https://albt-france.github.io/clinical-trial-startup-ba-case-study/dashboard/)**

<sub>Fallback links in this repository: [`site/report/clinical-ba-case-study.pdf`](site/report/clinical-ba-case-study.pdf) · [`site/dashboard/index.html`](site/dashboard/index.html) (download and open in a browser)</sub>

Independent case study. A **fictional mid-size pharmaceutical company's clinical operations product team** runs three
planning products: **Country Allocation**, **Site Selection** and **Start-Up Tracker**. The question: how can a business
analyst, in one quarter, make the backlog clearer, propose baseline measures the team can trust, and turn data and user
feedback into decisions the product manager can take?

- **PUBLIC DATA**: 5,000 trials from the EU Clinical Trials Information System (CTIS) public search, for context and calibration.
- **SIMULATED**: all company and product data (120 studies, 2,691 sites, 150 users, 4,000 feedback items).

## Key results

1. **Start-up did not get faster.** The recorded median from site selection to "activated" fell from 133 days (2025) to
   110 (2026). On a fixed definition (selection to site initiation visit) it fell from 140 to 127, and **every phase got
   slower** (Phase I 69 to 80, II 105 to 117, III 148 to 165 days). The rest is a definition change on 2025-07-01
   (21 days) and more Phase I studies (2% to 23% of activations): a Simpson effect. With 2025 weights, 2026 is 152 days.
2. **Users replace the Site Selection recommendation in two countries, for one reason.** 82% of site recommendations are
   kept overall and about 12% are replaced in most countries. In two countries, 47-49% are replaced, and 85% of those
   replacements say "competing studies at site". The fix is one user story, measured by the acceptance rate.
3. **A focused backlog: 4,000 messages, 11 items.** A simple duplicate helper (TF-IDF and cosine similarity, reviewed by a
   person) found 519 of the 600 known duplicates. For bugs, access and data issues, 97% of its proposals were confirmed.
   One bug explains 74 reports about bulk import after one release. Another 63 impossible dates come from a single data
   migration. The how-to spike after each release (3.5x for two weeks, bugs flat) is expected, so it is **not** escalated.
4. **Ready to act on.** The work produced 11 backlog items ready to import into Azure Boards (3 bugs with repro steps and 8 user stories
   with Given / When / Then criteria). It also produced 5 baseline options with their limits, a one-page product manager update and two
   escalations with a proposed next step. The final decisions stay with the product manager.

![Dashboard: cycle times and baselines tab](docs/img/dashboard.png)

## What is in the repository

| Path | Content |
|---|---|
| `site/report/clinical-ba-case-study.pdf` | 7-page report (pages 0-6) |
| `site/dashboard/index.html` | Interactive dashboard, 5 tabs, one self-contained file (Plotly) |
| `backlog/ado_import.csv`, `backlog/backlog.md` | Azure Boards CSV import (bugs + user stories) and readable list |
| `docs/triage_playbook.md` | From feedback to action, impact x urgency, message templates (M1) |
| `docs/baseline_options.md`, `docs/data_quality_assessment.md`, `docs/data_issues_log.md` | Baseline options, quality and limits (M2) |
| `docs/pm_update.md`, `docs/escalation_examples.md` | One-page update to the product manager, two escalations (M3) |
| `docs/glossary.md`, `docs/assumptions.md` | Study start-up terms; simulation assumptions |
| `sql/` | DuckDB SQL: load, quality checks, cycle times, decision patterns, feedback, CTIS landscape, `99_tests.sql` |
| `src/` | Fetch (CTIS, holidays), simulation, duplicate helper, leakage check, CSV, dashboard and PDF builders |
| `notebooks/clinical_ba_case_study.ipynb` | One executed notebook with every table behind the findings |
| `data/processed/`, `data/simulated/`, `data/output/` | CTIS extract (no sponsor names, neutral trial keys), simulated tables, results |

## Methods

- **Public data:** the CTIS public search endpoint (search results only, never trial details or contacts), 1 request per
  second, 50 pages of 100 at most, local cache. Phase labels are normalised, list and text formats are both parsed, and
  dates are converted from DD/MM/YYYY. Sponsor names, trial titles and trial numbers are not kept (trial numbers are replaced by
  neutral keys). Every published group has at least 5 trials.
- **Simulation:** countries per study, sites per country and gaps between country decisions are drawn from the CTIS
  distributions for pharmaceutical-company sponsors. Weekends and national public holidays move milestones. Durations are
  assumptions ([`docs/assumptions.md`](docs/assumptions.md)). Eight events are planted (data migration, duplicates,
  definition change, Simpson effect, decision pattern, clustered bug, leakage, false signal). Each one is found from the data alone by
  `sql/99_tests.sql` (11/11 tests pass). The answer key is not published.
- **Analysis:** DuckDB SQL (CTEs, window functions, ASOF join) and pandas. The triage helper uses TF-IDF and cosine
  similarity for duplicates, a word-pair spike alert and impact x urgency rules. It **proposes**, and a person decides. No
  language model is used in the analysis. One logistic regression is used only to show a leakage problem.
- **Simple on purpose:** no data pipeline and no advanced statistical modelling. The role leaves these out, and every
  number here can be explained in one sentence.
- **AI-assisted workflow:** I used Claude, mainly to write scripts faster. I drove the project: I defined the questions, chose and validated the data sources, made the analytical decisions and checked every result.

## How to rerun

```
pip install -r requirements.txt
python run_all.py
```

The processed CTIS and holiday files are included, so the run works offline. To fetch fresh public data, delete
`data/processed/ctis_*.csv` (the fetch respects the limits above). Microsoft Edge or Chrome is needed to print the PDF.

## Sources and terms of use

- **EU Clinical Trials Information System (CTIS)**, public search, [euclinicaltrials.eu](https://euclinicaltrials.eu/),
  extracted 2026-11-28. Figures are shown as published in CTIS. Source: European Medicines Agency. Reuse follows the
  [EMA legal notice](https://www.ema.europa.eu/en/about-us/legal-notice): reproduction is authorised if the source is
  acknowledged. The CTIS site has no separate terms page, so this notice is applied as the closest stated terms.
- **Nager.Date** public holidays API ([date.nager.at](https://date.nager.at/)), used for the working-day calendar.
- **Microsoft Learn**, [Import or update work items in bulk by using CSV files](https://learn.microsoft.com/en-us/azure/devops/boards/queries/import-work-items-from-csv),
  read 2026-11-28. Only "Work Item Type" and "Title" are required for new items. There are no ID, State or Assigned To columns, and HTML is kept in
  rich-text fields. The CSV uses Agile process field names. The import was checked against this documentation only, not in a live
  Azure DevOps project: check field names and the tag separator against the target project's process template.
- **ClinicalTrials.gov** was not used: its robots.txt disallows automated access to the API path.

## Limits

- All company and product data are simulated. They show the method, not facts about any company.
- The CTIS sample is the 5,000 most recent decisions (decisions from 2024-12-09), out of 12,938 trials. Site counts can
  change with amendments, and the first sponsor type listed is used.
- Cycle times exclude sites not yet activated on the snapshot date (2026-11-15). Some groups are small (20 Phase I sites in 2025).
- Duplicate precision and recall are measured against the simulation's answer key. On real data, they must be checked on a reviewed sample.
- This study gives no medical or regulatory advice and no opinion on any medicine or trial. It gives no cause for changes seen in public data.

---
Independent case study based on public data · fictional company and products · not affiliated with any employer or client
