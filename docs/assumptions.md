# Simulation assumptions

The company and its three products are **fictional**. All product data are **SIMULATED** with `src/simulate_product_data.py`
(seed 42). Public data are used only to calibrate sizes and gaps.

## Calibrated on PUBLIC DATA (EU CTIS search, 5,000 most recent decisions, extracted 2026-11-28)

| Item | How it is drawn |
|---|---|
| Countries per study | Empirical distribution of countries per trial for pharmaceutical-company sponsors, by phase (capped at 12) |
| Which countries | Weighted by how often each of 16 EU countries appears in pharmaceutical-company trials |
| Sites per country | Empirical distribution of sites per country, by phase (capped at 25) |
| Gap between country approvals | Empirical gap between a trial's first and each later country decision, by phase, gaps of 1 to 180 days (longer gaps are usually later additions of countries and are left out) |

## Assumptions (not from data)

| Item | Value |
|---|---|
| Studies | 120 (`ST001`-`ST120`), planning start January 2023 to October 2026 |
| Phase mix | 12% Phase I, 33% Phase II, 55% Phase III for studies starting before September 2025; 50% / 38% / 12% after |
| Allocation decision | 5-25 days after planning start |
| First regulatory submission to decision | 45-80 days |
| Site selected | Allocation decision + gamma(2, 12) days |
| Selection to initiation visit | Median 70 (Phase I), 105 (Phase II), 150 (Phase III) days, lognormal spread (sigma 0.22); x1.12 for sites selected from 2025-10-01; never earlier than approval + 5-20 days |
| Contract signed | 15-27 days before the visit, never before selection + 7 days or approval + 2 days |
| First patient in | 1-5 weeks after the visit (date only) |
| Working days | Weekends and national public holidays (Nager.Date) move a milestone to the next working day |
| Data entry gaps | 2.5% contract, 1.5% visit, 2% first patient in dates left blank |
| Snapshot | 2026-11-15: later dates are blank (not yet happened) |
| Users | 150 (`U001`-`U150`): study managers 35%, country leads 40%, site feasibility 25% |
| Feedback | 4,000 short texts from templates (no real user text), March 2023 to October 2026; 15% are duplicates sent through another channel |
| Releases | One per product about every 80-100 days |

## Planted events (answer key kept locally, not published)

1. Data migration in one country: part of the activation dates set before regulatory approval.
2. 15% duplicate feedback (other channel, re-worded, 0-5 days later).
3. Definition change on 2025-07-01: "site activated" = contract signed.
4. Simpson effect: more Phase I studies in 2026 while every phase gets slower.
5. Two countries where users override site recommendations in more than 40% of cases, mostly for one reason.
6. A clustered bug: about 60 reports on the Site Selection bulk import after one release.
7. Leakage: `first_patient_in_date` makes a "slow site" model look near-perfect.
8. False signal: how-to questions rise for two weeks after each release, then return to normal.
