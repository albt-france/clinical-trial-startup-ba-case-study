-- 99_tests.sql - each simulated event is found from the data alone, no published aggregate is below 5, totals agree.
-- Run after src/run_sql.py, src/triage_assist.py and src/leakage_check.py:  python src/run_sql.py --tests

CREATE OR REPLACE TABLE tests AS
WITH
t1 AS (SELECT count(*) FILTER (WHERE impossible > 0) AS countries, max(impossible) AS n,
              min(first_visit_affected) AS first_visit FROM dq_impossible_by_country),
t2 AS (SELECT count(*) AS n FROM read_csv_auto('data/output/triage_duplicate_candidates.csv')),
t3 AS (SELECT max(median_gap_days) FILTER (WHERE period = 'before 2025-07-01') AS before_gap,
              max(median_gap_days) FILTER (WHERE period = 'after 2025-07-01') AS after_gap FROM ct_definition_effect),
t4a AS (SELECT max(median_consistent) FILTER (WHERE activation_year = 2025) AS y25, max(median_consistent) FILTER (WHERE activation_year = 2026) AS y26 FROM ct_by_year),
t4b AS (SELECT count(*) AS phases_up FROM (SELECT phase, max(median_days) FILTER (WHERE activation_year = 2026) - max(median_days) FILTER (WHERE activation_year = 2025) AS d
                                         FROM ct_by_year_phase GROUP BY phase) WHERE d > 0),
t5 AS (SELECT count(*) AS n, min(top_reason_share) AS share FROM dp_by_country WHERE override_rate > 0.40),
t6 AS (SELECT max(items_6_weeks_after) AS after_n, max(items_6_weeks_before) AS before_n FROM fb_bulk_release),
t7 AS (SELECT max(auc_held_out_studies) FILTER (WHERE model LIKE 'with %') AS leak, max(auc_held_out_studies) FILTER (WHERE model LIKE 'without %') AS honest
       FROM read_csv_auto('data/output/leakage_check.csv')),
t8 AS (SELECT max(ratio) FILTER (WHERE category = 'how_to') AS howto, max(ratio) FILTER (WHERE category LIKE 'bug%') AS bug FROM fb_release_effect),
t9 AS (SELECT least((SELECT min(trials) FROM ctis_by_phase_sponsor), (SELECT min(trials) FROM ctis_top_countries), (SELECT min(trials) FROM ctis_by_phase),
                    (SELECT min(multi_country_trials) FROM ctis_decision_spread), (SELECT min(multi_country_trials) FROM ctis_spread_buckets),
                    (SELECT min(trials) FROM ctis_monthly), (SELECT min(decisions) FROM dp_by_country), (SELECT min(sites) FROM ct_by_country)) AS min_group),
t10 AS (SELECT (SELECT sum(items) FROM fb_by_category) AS fb_sum, (SELECT count(*) FROM feedback) AS fb_n,
               (SELECT sum(trials) FROM ctis_by_phase) AS ctis_sum, (SELECT count(*) FROM ctis_clean) AS ctis_n,
               (SELECT count(*) FROM recommendations WHERE rec_type = 'site_selection') AS rec_sites, (SELECT count(*) FROM milestones) AS sites),
t11 AS (SELECT count(*) AS n FROM information_schema.columns
        WHERE table_name LIKE 'ctis%' AND (lower(column_name) LIKE '%sponsor_name%' OR lower(column_name) IN ('sponsor', 'ct_number', 'contact', 'title')))
SELECT 'T01' AS test_id, 'Event 1: impossible activations in one country only, after the migration' AS test,
       (t1.countries = 1 AND t1.n >= 5 AND t1.first_visit >= DATE '2025-03-01') AS passed, concat(t1.countries, ' country, ', t1.n, ' sites, from ', t1.first_visit) AS observed FROM t1
UNION ALL SELECT 'T02', 'Event 2: duplicate candidates proposed (~600 expected)', (t2.n BETWEEN 450 AND 1100), concat(t2.n, ' candidates') FROM t2
UNION ALL SELECT 'T03', 'Event 3: definition change shortens recorded cycle time by ~3 weeks', (t3.before_gap = 0 AND t3.after_gap BETWEEN -28 AND -14), concat(t3.before_gap, ' / ', t3.after_gap, ' days') FROM t3
UNION ALL SELECT 'T04', 'Event 4: Simpson - overall median down in 2026, up in every phase', (t4a.y26 < t4a.y25 AND t4b.phases_up = 3), concat(t4a.y25, ' -> ', t4a.y26, ', phases up: ', t4b.phases_up) FROM t4a, t4b
UNION ALL SELECT 'T05', 'Event 5: two countries override > 40% with one dominant reason', (t5.n = 2 AND t5.share >= 0.6), concat(t5.n, ' countries, min share ', t5.share) FROM t5
UNION ALL SELECT 'T06', 'Event 6: clustered bulk-import bug after one release', (t6.after_n >= 50 AND t6.before_n <= 3), concat(t6.after_n, ' after vs ', t6.before_n, ' before') FROM t6
UNION ALL SELECT 'T07', 'Event 7: leakage - near-perfect AUC only with first_patient_in_date', (t7.leak >= 0.95 AND t7.honest < 0.7), concat(t7.leak, ' vs ', t7.honest) FROM t7
UNION ALL SELECT 'T08', 'Event 8: how-to spike after releases, bugs flat (false signal, not escalated)', (t8.howto >= 2 AND t8.bug BETWEEN 0.7 AND 1.3), concat(t8.howto, 'x vs ', t8.bug, 'x') FROM t8
UNION ALL SELECT 'T09', 'No published group below 5 (CTIS and per-country tables)', (t9.min_group >= 5), concat('min group ', t9.min_group) FROM t9
UNION ALL SELECT 'T10', 'Totals agree (feedback, CTIS trials, one site decision per site)', (t10.fb_sum = t10.fb_n AND t10.ctis_sum <= t10.ctis_n AND t10.ctis_sum >= 0.99 * t10.ctis_n AND t10.rec_sites = t10.sites),
       concat(t10.fb_sum, '/', t10.fb_n, ', ', t10.ctis_sum, '/', t10.ctis_n, ', ', t10.rec_sites, '/', t10.sites) FROM t10
UNION ALL SELECT 'T11', 'No sponsor name, trial number, title or contact column in CTIS tables', (t11.n = 0), concat(t11.n, ' columns') FROM t11;
