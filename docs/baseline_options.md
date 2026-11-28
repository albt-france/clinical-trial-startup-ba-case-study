# Baseline options for product value (M2)

**Purpose:** give the product manager the evidence to choose baseline and success measures for the three products.
**The decision belongs to the product manager and the business owners**; this note compares options and recommends.
Data: **SIMULATED** milestones (120 studies, 2,691 sites, activations 2023 to October 2026) and recommendations.

## Candidates

| # | Measure | Exact definition | Source | Current value (SIMULATED) | Data quality | Limits | Recommendation |
|---|---|---|---|---|---|---|---|
| 1 | **Site cycle time** (consistent) | Median days from `site_selected_date` to `site_initiation_visit_date`, by phase, by year of the visit | Start-Up Tracker | Phase I 79, Phase II 109, Phase III 151 days (all years) | 95% of sites have both dates; definition stable since 2023 | Censored: sites not yet activated are excluded; read by phase, never pooled | **Primary baseline.** Report by phase, with a mix-adjusted total |
| 2 | Site cycle time (as recorded) | Median days from `site_selected_date` to `site_activated_date` | Start-Up Tracker | 133 days before 2025-07-01, 113 after | The meaning of "activated" changed on 2025-07-01 (contract instead of visit); 63 impossible records in one country | Not comparable over time | **Do not use as a baseline** until history is restated |
| 3 | Time to first site activated | Days from the first country allocation decision of a study to its first initiation visit | Start-Up Tracker + Country Allocation | Per study (see `ct_study_first_activation`) | Good, one value per study | Only 120 studies: one study moves the median; a portfolio indicator, not a sprint metric | Secondary, reported quarterly |
| 4 | Recommendation acceptance rate | Share of site decisions where the user keeps the tool's first choice | Site Selection | 82% overall; 51-53% in two countries | Complete (reason required on override) | Acceptance is not value: users may accept weak advice. Read with the override reasons | **Primary for Site Selection**, by country, with reasons |
| 5 | Allocation proposal acceptance | Share of country allocation proposals kept unchanged | Country Allocation | 46% | Complete | Small changes (plus or minus 1 site) count as "changed" | Track, but define "accepted" first (exact or within 1 site?) |

## What I recommend

1. Use **site cycle time on the consistent definition (selection to initiation visit), by phase** as the start-up baseline.
   The pooled median hides the phase mix: in 2026 it fell from 140 to 127 days, while every phase got slower
   (Phase I 69 to 80, Phase II 105 to 117, Phase III 148 to 165). With 2025 weights, 2026 is 152 days, not 127.
2. Restate history before using the recorded "activated" date, or keep both measures with explicit names.
3. Use **acceptance rate with override reasons** for Site Selection; a rise after the competing-studies change is the
   first success signal.
4. Freeze the definitions in the definitions log and show them on every report.

## Decisions needed from the product manager

- Which measure is the headline for each product (proposed: 1 for Start-Up Tracker, 4 for Site Selection, 5 for Country Allocation)?
- Mix-adjusted total: which reference year for weights (proposed: 2025)?
- Restate pre-July-2025 activations or show two series?
