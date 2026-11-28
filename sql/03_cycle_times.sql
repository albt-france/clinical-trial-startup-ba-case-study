-- 03_cycle_times.sql - historical cycle times between milestones.
-- Two definitions of "site selection -> activation":
--   recorded   = site_activated_date - site_selected_date (follows whatever definition was in force)
--   consistent = site_initiation_visit_date - site_selected_date (same meaning over the whole period)
-- Rows that fail QC01 (activation before approval) are quarantined from the recorded measure.

CREATE OR REPLACE TABLE ct_sites AS
SELECT m.*,
       CASE WHEN site_activated_date >= regulatory_approval_date THEN date_diff('day', site_selected_date, site_activated_date) END AS days_recorded,
       date_diff('day', site_selected_date, site_initiation_visit_date) AS days_consistent,
       date_diff('day', allocation_decision_date, site_selected_date) AS days_alloc_to_selection,
       date_diff('day', regulatory_approval_date, site_initiation_visit_date) AS days_approval_to_siv,
       date_diff('day', contract_signed_date, site_initiation_visit_date) AS days_contract_to_siv,
       year(site_initiation_visit_date) AS activation_year,
       date_trunc('month', coalesce(site_initiation_visit_date, site_activated_date)) AS activation_month
FROM milestones m ORDER BY site_id;

-- Simpson check: by activation year and phase, consistent definition
CREATE OR REPLACE TABLE ct_by_year_phase AS
SELECT activation_year, phase, count(*) AS sites,
       median(days_consistent) AS median_days, quantile_cont(days_consistent, 0.25) AS p25_days, quantile_cont(days_consistent, 0.75) AS p75_days
FROM ct_sites WHERE days_consistent IS NOT NULL GROUP BY ALL HAVING count(*) >= 5 ORDER BY 1, 2;

CREATE OR REPLACE TABLE ct_by_year AS
SELECT activation_year, count(*) AS sites,
       median(days_consistent) AS median_consistent,
       median(days_recorded) AS median_recorded,
       round(avg(CASE WHEN phase = 'Phase I' THEN 1 ELSE 0 END), 3) AS share_phase_1,
       round(avg(CASE WHEN phase = 'Phase III' THEN 1 ELSE 0 END), 3) AS share_phase_3
FROM ct_sites WHERE days_consistent IS NOT NULL GROUP BY 1 ORDER BY 1;

-- Same mix as 2025, 2026 durations: what the 2026 median would be without the phase-mix shift (simple reweighting)
CREATE OR REPLACE TABLE ct_mix_adjusted AS
WITH w AS (SELECT phase, count(*) * 1.0 / sum(count(*)) OVER () AS w2025 FROM ct_sites WHERE activation_year = 2025 AND days_consistent IS NOT NULL GROUP BY phase),
y AS (SELECT activation_year, phase, median(days_consistent) AS med FROM ct_sites WHERE activation_year IN (2025, 2026) GROUP BY ALL)
SELECT y.activation_year, round(sum(w.w2025 * y.med), 1) AS mix_adjusted_median_2025_weights
FROM y JOIN w USING (phase) GROUP BY 1 ORDER BY 1;

-- Definition change: recorded vs consistent by month of activation
CREATE OR REPLACE TABLE ct_monthly AS
SELECT activation_month, count(*) AS sites,
       median(days_recorded) AS median_recorded, median(days_consistent) AS median_consistent,
       median(days_recorded - days_consistent) AS median_gap_recorded_minus_consistent
FROM ct_sites WHERE activation_month IS NOT NULL AND activation_month < DATE '2026-11-01'
GROUP BY 1 HAVING count(*) >= 5 ORDER BY 1;

CREATE OR REPLACE TABLE ct_definition_effect AS
SELECT CASE WHEN contract_signed_date >= DATE '2025-07-01' THEN 'after 2025-07-01' ELSE 'before 2025-07-01' END AS period,
       count(*) AS sites, median(days_recorded) AS median_recorded, median(days_consistent) AS median_consistent,
       median(days_recorded - days_consistent) AS median_gap_days
FROM ct_sites WHERE days_recorded IS NOT NULL AND days_consistent IS NOT NULL GROUP BY 1 ORDER BY 1 DESC;

-- Step durations by phase (consistent dates only)
CREATE OR REPLACE TABLE ct_steps AS
SELECT phase, step, count(*) AS sites, median(d) AS median_days, quantile_cont(d, 0.25) AS p25_days, quantile_cont(d, 0.75) AS p75_days
FROM (
    SELECT phase, '1 Allocation -> site selected' AS step, days_alloc_to_selection AS d FROM ct_sites UNION ALL
    SELECT phase, '2 Site selected -> initiation visit', days_consistent FROM ct_sites UNION ALL
    SELECT phase, '3 Regulatory approval -> initiation visit', days_approval_to_siv FROM ct_sites UNION ALL
    SELECT phase, '4 Contract signed -> initiation visit', days_contract_to_siv FROM ct_sites
) WHERE d IS NOT NULL GROUP BY ALL HAVING count(*) >= 5 ORDER BY phase, step;

CREATE OR REPLACE TABLE ct_by_country AS
SELECT country_code, count(*) AS sites, median(days_consistent) AS median_days,
       quantile_cont(days_consistent, 0.25) AS p25_days, quantile_cont(days_consistent, 0.75) AS p75_days,
       rank() OVER (ORDER BY median(days_consistent)) AS rank_fastest
FROM ct_sites WHERE days_consistent IS NOT NULL GROUP BY 1 HAVING count(*) >= 5 ORDER BY median_days, country_code;

-- Study-level: days from first allocation decision to first site activated (candidate baseline)
CREATE OR REPLACE TABLE ct_study_first_activation AS
SELECT study_id, phase, min(allocation_decision_date) AS first_allocation, min(site_initiation_visit_date) AS first_siv,
       date_diff('day', min(allocation_decision_date), min(site_initiation_visit_date)) AS days_to_first_activation,
       count(*) AS sites, count(site_initiation_visit_date) AS sites_activated
FROM milestones GROUP BY ALL ORDER BY study_id;
