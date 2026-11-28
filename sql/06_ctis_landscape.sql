-- 06_ctis_landscape.sql - PUBLIC DATA: EU CTIS trial search, 5,000 most recent decisions (extracted 2026-11-28).
-- No sponsor names are kept; every published group has at least 5 trials.

CREATE OR REPLACE TABLE ctis_clean AS
SELECT *,
       CASE WHEN phase LIKE 'Human Pharmacology%' THEN 'Phase I'
            WHEN phase LIKE 'Phase I and Phase II%' THEN 'Phase I/II'
            WHEN phase LIKE '%(Phase II)' THEN 'Phase II'
            WHEN phase LIKE 'Phase II and Phase III%' THEN 'Phase II/III'
            WHEN phase LIKE '%(Phase III)' THEN 'Phase III'
            WHEN phase LIKE 'Phase III and phase IV%' THEN 'Phase III/IV'
            WHEN phase LIKE '%(Phase IV)' THEN 'Phase IV' ELSE 'Other' END AS phase_group,
       CASE trim(split_part(sponsor_type, ',', 1))
            WHEN 'Pharmaceutical company' THEN 'Pharmaceutical company'
            WHEN 'Hospital/Clinic/Other health care facility' THEN 'Hospital or clinic'
            WHEN 'Educational Institution' THEN 'Academic'
            ELSE 'Other non-commercial or unspecified' END AS sponsor_group,
       date_diff('day', first_country_decision, last_country_decision) AS decision_spread_days
FROM ctis_trials;

CREATE OR REPLACE TABLE ctis_summary AS
SELECT count(*) AS trials, min(decision_date_overall) AS first_decision, max(decision_date_overall) AS last_decision,
       count(*) FILTER (WHERE sponsor_group = 'Pharmaceutical company') AS pharma_trials,
       median(n_countries) AS median_countries, median(n_sites) AS median_sites,
       round(avg(CASE WHEN n_countries > 1 THEN 1 ELSE 0 END), 3) AS share_multi_country,
       DATE '2026-11-28' AS extraction_date
FROM ctis_clean;

CREATE OR REPLACE TABLE ctis_by_phase_sponsor AS
SELECT phase_group, sponsor_group, count(*) AS trials,
       median(n_countries) AS median_countries, quantile_cont(n_countries, 0.75) AS p75_countries,
       median(n_sites) AS median_sites, quantile_cont(n_sites, 0.75) AS p75_sites,
       round(avg(CASE WHEN n_countries > 1 THEN 1 ELSE 0 END), 3) AS share_multi_country
FROM ctis_clean GROUP BY ALL HAVING count(*) >= 5 ORDER BY phase_group, sponsor_group;

CREATE OR REPLACE TABLE ctis_by_phase AS
SELECT phase_group, count(*) AS trials, median(n_countries) AS median_countries, median(n_sites) AS median_sites,
       round(avg(CASE WHEN n_countries > 1 THEN 1 ELSE 0 END), 3) AS share_multi_country,
       round(avg(CASE WHEN sponsor_group = 'Pharmaceutical company' THEN 1 ELSE 0 END), 3) AS share_pharma
FROM ctis_clean GROUP BY 1 HAVING count(*) >= 5 ORDER BY 1;

CREATE OR REPLACE TABLE ctis_top_countries AS
SELECT tc.country, count(DISTINCT tc.trial_key) AS trials,
       count(DISTINCT tc.trial_key) FILTER (WHERE c.sponsor_group = 'Pharmaceutical company') AS pharma_trials,
       sum(tc.n_sites) AS sites, median(tc.n_sites) AS median_sites_per_trial,
       round(100.0 * count(DISTINCT tc.trial_key) / (SELECT count(*) FROM ctis_clean), 1) AS pct_of_trials
FROM ctis_trial_countries tc JOIN ctis_clean c USING (trial_key)
GROUP BY 1 HAVING count(DISTINCT tc.trial_key) >= 5 ORDER BY trials DESC, country;

-- Days between the first and the last country decision of the same multi-country trial
CREATE OR REPLACE TABLE ctis_decision_spread AS
SELECT phase_group, sponsor_group, count(*) AS multi_country_trials,
       median(decision_spread_days) AS median_spread_days, quantile_cont(decision_spread_days, 0.75) AS p75_spread_days,
       round(avg(CASE WHEN decision_spread_days = 0 THEN 1 ELSE 0 END), 3) AS share_same_day
FROM ctis_clean WHERE n_country_decisions > 1
GROUP BY ALL HAVING count(*) >= 5 ORDER BY phase_group, sponsor_group;

CREATE OR REPLACE TABLE ctis_spread_buckets AS
SELECT CASE WHEN decision_spread_days = 0 THEN '0 days'
            WHEN decision_spread_days <= 30 THEN '1-30 days'
            WHEN decision_spread_days <= 90 THEN '31-90 days'
            WHEN decision_spread_days <= 180 THEN '91-180 days' ELSE 'over 180 days' END AS spread_bucket,
       count(*) AS multi_country_trials
FROM ctis_clean WHERE n_country_decisions > 1 GROUP BY 1 HAVING count(*) >= 5 ORDER BY min(decision_spread_days);

CREATE OR REPLACE TABLE ctis_monthly AS
SELECT date_trunc('month', decision_date_overall) AS month, sponsor_group, count(*) AS trials
FROM ctis_clean WHERE decision_date_overall IS NOT NULL GROUP BY ALL HAVING count(*) >= 5 ORDER BY 1, 2;
