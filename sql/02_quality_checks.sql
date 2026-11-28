-- 02_quality_checks.sql - milestone data quality: impossible sequences, missing dates, duplicates, definition changes.

CREATE OR REPLACE TABLE dq_checks AS
WITH m AS (SELECT * FROM milestones),
n AS (SELECT count(*) AS total FROM m),
checks AS (
    SELECT 'QC01' AS check_id, 'Validity' AS dimension, 'Site activated before regulatory approval' AS rule,
           count(*) FILTER (WHERE site_activated_date < regulatory_approval_date) AS failing_rows FROM m
    UNION ALL SELECT 'QC02', 'Validity', 'Site initiation visit before site selection',
           count(*) FILTER (WHERE site_initiation_visit_date < site_selected_date) FROM m
    UNION ALL SELECT 'QC03', 'Validity', 'Contract signed after site initiation visit',
           count(*) FILTER (WHERE contract_signed_date > site_initiation_visit_date) FROM m
    UNION ALL SELECT 'QC04', 'Completeness', 'Contract date missing although the site initiation visit is recorded',
           count(*) FILTER (WHERE contract_signed_date IS NULL AND site_initiation_visit_date IS NOT NULL) FROM m
    UNION ALL SELECT 'QC05', 'Completeness', 'Site initiation visit missing although first patient in is recorded',
           count(*) FILTER (WHERE site_initiation_visit_date IS NULL AND first_patient_in_date IS NOT NULL) FROM m
    UNION ALL SELECT 'QC06', 'Uniqueness', 'Duplicate site_id',
           (SELECT count(*) - count(DISTINCT site_id) FROM m)
    UNION ALL SELECT 'QC07', 'Consistency', 'Activation date equals contract date (definition in force from 2025-07-01)',
           count(*) FILTER (WHERE site_activated_date = contract_signed_date AND site_activated_date <> site_initiation_visit_date) FROM m
    UNION ALL SELECT 'QC08', 'Timeliness', 'Selected more than 300 days ago, still not activated (open or missing)',
           count(*) FILTER (WHERE site_activated_date IS NULL AND site_selected_date < DATE '2026-11-15' - INTERVAL 300 DAY) FROM m
)
SELECT c.*, n.total AS total_rows, round(100.0 * failing_rows / n.total, 2) AS pct_rows
FROM checks c CROSS JOIN n ORDER BY check_id;

-- Where and when QC01 happens: one country, only after a given date -> a migration, not a process issue
CREATE OR REPLACE TABLE dq_impossible_by_country AS
SELECT country_code,
       count(*) AS sites,
       count(*) FILTER (WHERE site_activated_date < regulatory_approval_date) AS impossible,
       min(coalesce(site_initiation_visit_date, contract_signed_date)) FILTER (WHERE site_activated_date < regulatory_approval_date) AS first_visit_affected,
       min(site_activated_date) FILTER (WHERE site_activated_date < regulatory_approval_date) AS first_bad_activation,
       round(100.0 * count(*) FILTER (WHERE site_activated_date < regulatory_approval_date) / count(*), 1) AS pct_impossible
FROM milestones GROUP BY country_code HAVING count(*) >= 5 ORDER BY impossible DESC, country_code;

CREATE OR REPLACE TABLE dq_impossible_monthly AS
-- by month of the initiation visit (date not touched by the migration)
SELECT date_trunc('month', coalesce(site_initiation_visit_date, contract_signed_date)) AS visit_month, country_code,
       count(*) FILTER (WHERE site_activated_date < regulatory_approval_date) AS impossible, count(*) AS sites
FROM milestones WHERE country_code IN (SELECT country_code FROM dq_impossible_by_country WHERE impossible > 0)
GROUP BY ALL ORDER BY 1, 2;

-- Share of activation dates equal to the contract date, by month: shows when the definition changed
CREATE OR REPLACE TABLE dq_definition_monthly AS
SELECT date_trunc('month', site_activated_date) AS activation_month,
       count(*) AS activations,
       round(avg(CASE WHEN site_activated_date = contract_signed_date AND site_activated_date <> site_initiation_visit_date THEN 1 ELSE 0 END), 3) AS share_equal_contract
FROM milestones WHERE site_activated_date IS NOT NULL AND site_activated_date >= regulatory_approval_date
GROUP BY 1 ORDER BY 1;

CREATE OR REPLACE TABLE dq_missing AS
SELECT 'allocation_decision_date' AS column_name, count(*) FILTER (WHERE allocation_decision_date IS NULL) AS missing, count(*) AS total FROM milestones
UNION ALL SELECT 'site_selected_date' AS column_name, count(*) FILTER (WHERE site_selected_date IS NULL) AS missing, count(*) AS total FROM milestones
UNION ALL SELECT 'regulatory_approval_date' AS column_name, count(*) FILTER (WHERE regulatory_approval_date IS NULL) AS missing, count(*) AS total FROM milestones
UNION ALL SELECT 'contract_signed_date' AS column_name, count(*) FILTER (WHERE contract_signed_date IS NULL) AS missing, count(*) AS total FROM milestones
UNION ALL SELECT 'site_initiation_visit_date' AS column_name, count(*) FILTER (WHERE site_initiation_visit_date IS NULL) AS missing, count(*) AS total FROM milestones
UNION ALL SELECT 'site_activated_date' AS column_name, count(*) FILTER (WHERE site_activated_date IS NULL) AS missing, count(*) AS total FROM milestones
UNION ALL SELECT 'first_patient_in_date' AS column_name, count(*) FILTER (WHERE first_patient_in_date IS NULL) AS missing, count(*) AS total FROM milestones
ORDER BY missing DESC, column_name;
