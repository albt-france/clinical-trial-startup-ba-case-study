# Data quality assessment (M2)

Scope: milestone, recommendation and feedback tables of the **SIMULATED** product data (snapshot 2026-11-15), plus the
**PUBLIC DATA** extract from the EU Clinical Trials Information System (CTIS). Checks are in `sql/02_quality_checks.sql`;
results in `data/output/dq_checks.csv`. Open issues are tracked in [data_issues_log.md](data_issues_log.md).

## Milestones (2,691 sites)

| Check | Dimension | Rule | Failing | Share | Reading |
|---|---|---|---|---|---|
| QC01 | Validity | Site activated before regulatory approval | 63 | 2.3% | All in one country (PL), all with a visit on or after 2025-03-10: a migration issue, not a process issue |
| QC02 | Validity | Initiation visit before site selection | 0 | 0% | OK |
| QC03 | Validity | Contract signed after initiation visit | 0 | 0% | OK |
| QC04 | Completeness | Initiation visit recorded, contract date missing | 60 | 2.2% | Blocks the contract-based measure for these sites |
| QC05 | Completeness | First patient in recorded, initiation visit missing | 39 | 1.4% | Should be impossible: validation gap (bug) |
| QC06 | Uniqueness | Duplicate site ID | 0 | 0% | OK |
| QC07 | Consistency | Activation date equals contract date | 937 | 34.8% | 0% of activations until June 2025, 55% in July, 98% in August, 94% in September: definition change |
| QC08 | Timeliness | Selected more than 300 days ago, not activated | 23 | 0.9% | Open sites or missing dates: review with country leads |

Missing dates (all causes, including sites not yet at that step on the snapshot date): first patient in 166, contract 136,
initiation visit 135, activation 98, regulatory approval 28, site selected 9, allocation 0.

## Definition change (the largest risk for baselines)

The definitions log records that from **2025-07-01** "site activated" means the contract is signed, not the initiation
visit. On the same sites the recorded cycle time is 21 days shorter (median 113 vs 133 days). The change was announced
in an operations process update, not in the product release notes, so a report reader would see a faster start-up that
did not happen.

## Feedback (4,000 items)

- About 15% of items are the same problem sent through a second channel (e-mail and portal). Duplicates inflate volumes
  and split the conversation with the user.
- Reported severity is not reliable for priority: 316 items marked "Critical", 81 still P1 after impact x urgency.
- Texts are short and free: categories are set by the person who logs the item.

## Public data (CTIS)

- 5,000 most recent trials by decision date (decisions 2024-12-09 to 2026-11-26), extracted 2026-11-28 from the public
  search, 50 pages at most: older trials are not in the sample.
- `trialCountries` arrives as a list or as a text that looks like a list; both are parsed. Dates are DD/MM/YYYY and the
  per-country decision field mixes countries in one text; both are parsed. Phase labels contain double spaces.
- Sponsor type can list several types; the first is used. No sponsor name, trial title, contact or trial number is kept.
- Site counts are as published per country; they can change when a trial is amended.
