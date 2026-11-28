# Escalation examples (M3)

When I cannot resolve something myself, I escalate with context, evidence, options and a proposed next step, so the
decision takes minutes, not a meeting. Data: SIMULATED.

## Escalation 1: Site Selection bulk import is blocking site feasibility teams

**To:** product manager, dev team lead · **When:** 2025-12-15 (week 1 after release 2.5) · **Priority proposed:** P1

- **Context:** release 2.5 (2025-12-10) introduced a new bulk import engine for site lists.
- **Evidence:** 16 bug reports mentioning "bulk import" in the first week, then 30 in the second (usual level 0 per week);
  the spike alert flagged the word pairs "bulk import", "200 rows", "error 500". Reproduced with a 250-row file:
  timeout, and only 200 rows kept when it completes. Users in start-up studies re-upload and create duplicate sites.
- **Impact:** every site feasibility user preparing a site list of more than 200 sites; studies in start-up now.
- **What I already did:** one bug with steps and evidence; all reports linked to it; workaround (batches of 200 rows or
  fewer) sent personally to each reporter; duplicate sites listed for clean-up.
- **Options:** (a) hotfix of the import limit; (b) roll back the import engine; (c) keep the workaround until the next release.
- **Proposed next step:** (a) hotfix this sprint, with (c) in the meantime. **Decision needed by:** 2025-12-17.

## Escalation 2: activation dates restated in one country after the migration

**To:** product manager, data owner for clinical operations data · **When:** 2026-11-28 · **Priority proposed:** P2

- **Context:** the activation date of 63 sites in one country (PL) is earlier than their regulatory approval, which is not
  possible. All have an initiation visit on or after 2025-03-10, the date of the data migration for that country.
- **Evidence:** quality check QC01; no other country is affected; the share is 27.6% of the country's sites.
- **Impact:** recorded activation counts and cycle times for that country are wrong; the portfolio median moves slightly.
- **Why I escalate:** the correct dates are in the pre-migration source, which I do not own; correcting them changes
  official figures already reported.
- **Options:** (a) restore from the source, then re-run QC01; (b) exclude these sites from reports until fixed, with a note;
  (c) leave as is (not recommended).
- **Proposed next step:** (b) now and (a) within two sprints; add the validation rule so it cannot happen again.
