# Update for the product manager: first quarter (M3)

**To:** product manager, clinical operations planning products · **From:** business analyst · **Data:** SIMULATED product
data (snapshot 2026-11-15) and PUBLIC DATA from the EU CTIS (extracted 2026-11-28)

## In one line
Start-up did not get faster in 2026: the reported gain comes from a definition change and a shift to Phase I studies.
Two fixes and one recommendation change are ready for refinement; three decisions are yours.

## Three findings

| # | Finding | Evidence | So what |
|---|---|---|---|
| 1 | **The "faster start-up" is not real** | Recorded selection-to-activation median: 133 days (2025) to 110 (2026). On a fixed definition (selection to initiation visit) it is 140 to 127, and **every phase is slower**: Phase I 69 to 80, II 105 to 117, III 148 to 165. The rest is the definition change of 2025-07-01 (21 days) and more Phase I studies (2% to 23% of activations) | Do not report a gain. Choose a baseline on a fixed definition, by phase |
| 2 | **Users override Site Selection in two countries, for one reason** | Site decisions: 82% accepted overall, about 12% overridden elsewhere, 49% in IT and 47% in NL; 85% of these overrides say "Competing studies at site" | The recommendation rule misses site workload. One story, measurable with the acceptance rate |
| 3 | **One bug behind 74 reports; one data issue behind 63 impossible dates** | Bulk import in Site Selection 2.5 (2025-12-10): 74 bug reports in 6 weeks, 0 before. In PL, 63 sites "activated" before approval, all after the 2025-03-10 migration | One P1 bug, one P2 data bug and one validation story instead of 137 separate tickets |

Not a finding: "how do I" questions rise 3.5x for two weeks after each release, while bug reports stay flat. That is
users meeting a new screen, not a drop in quality. Answer: a one-page release guide, not an escalation.

## Proposed backlog items (full list: `backlog/backlog.md`, 11 items ready to import)

1. **Bug P1**: bulk import fails over 200 rows (Site Selection 2.5), workaround sent to users.
2. **Story P2**: take competing studies at a site into account in the Site Selection recommendation.
3. **Story P2**: report cycle time on a fixed definition and label the 2025-07-01 change.

## Decisions needed (yours)

1. Baseline for Start-Up Tracker: consistent cycle time by phase (recommended) or recorded measure restated?
2. Competing-studies change: all countries, or a first version in IT and NL with a before/after comparison?
3. Restore PL activation dates from the pre-migration source (data owner needed) or exclude them until fixed?

## Limits
Simulated product data, calibrated on public CTIS distributions; no real company data. Cycle times exclude sites not
yet activated. The 2025 vs 2026 comparison has 20 Phase I sites in 2025: direction clear, size uncertain.
