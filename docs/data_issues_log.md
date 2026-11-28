# Data issues log

Same format as a QA issues log: one row per issue, rule, severity, evidence, decision, owner (role), status.
Data: **SIMULATED** product data unless marked PUBLIC DATA.

| ID | Found | Dataset | Rule / check | Severity | Description | Records | Impact | Decision | Owner (role) | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| DI-01 | 2026-11-28 | milestones | QC01 | error | Activation date before regulatory approval, one country, visits from 2025-03-10 (migration date) | 63 sites (27.6% of the country) | Recorded cycle time and activation counts wrong for that country | Quarantine from the recorded measure; bug raised to restore dates; validation story | Data steward + dev team | Open |
| DI-02 | 2026-11-28 | milestones / definitions_log | QC07 | warning | "Site activated" redefined as contract signed from 2025-07-01 | 937 sites after the change | Recorded cycle time 21 days shorter on the same sites; trend unreadable | Baseline on the consistent definition; story to label reports | Product manager | Decision needed |
| DI-03 | 2026-11-28 | milestones | QC04 | warning | Initiation visit recorded without contract date | 60 sites | Contract-based measure missing | Prompt for contract date (story) | Product team | Open |
| DI-04 | 2026-11-28 | milestones | QC05 | error | First patient in recorded without initiation visit | 39 sites | Sequence cannot be checked | Validation bug | Dev team | Open |
| DI-05 | 2026-11-28 | feedback | Duplicates | warning | Same issue sent by e-mail and portal | ~600 items (15%) | Volumes inflated, users get several answers | Duplicate candidates reviewed by the analyst; portal suggests similar items (story) | Business analyst | In progress |
| DI-06 | 2026-11-28 | milestones | Leakage | info | `first_patient_in_date` is known only after activation | all | A "slow site" model looks near-perfect with it (AUC 0.98) and has no signal without it (0.48) | Column excluded from any predictive use; no model shipped | Business analyst | Closed |
| DI-07 | 2026-11-28 | CTIS (PUBLIC DATA) | Format | info | `trialCountries` sometimes text, sometimes list; dates DD/MM/YYYY; decision dates of several countries in one field | 5,000 trials | Parsing errors if read naively | Parser handles both forms; tests on totals | Business analyst | Closed |
| DI-08 | 2026-11-28 | CTIS (PUBLIC DATA) | Coverage | info | Only the 5,000 most recent decisions (50-page cap); decisions from 2024-12-09 | 5,000 of 12,938 trials | Not the full register; older trials missing | Stated in every chart and in the limits | Business analyst | Accepted |
