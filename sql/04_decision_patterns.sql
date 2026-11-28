-- 04_decision_patterns.sql - how users act on tool recommendations (countries with >= 5 decisions only).

CREATE OR REPLACE TABLE dp_overall AS
SELECT product, rec_type, count(*) AS decisions, round(avg(CASE WHEN accepted THEN 1 ELSE 0 END), 3) AS acceptance_rate
FROM recommendations GROUP BY ALL ORDER BY 1;

CREATE OR REPLACE TABLE dp_by_country AS
WITH s AS (SELECT * FROM recommendations WHERE rec_type = 'site_selection'),
reasons AS (
    SELECT country_code, override_reason, count(*) AS n,
           row_number() OVER (PARTITION BY country_code ORDER BY count(*) DESC, override_reason) AS rk
    FROM s WHERE NOT accepted GROUP BY country_code, override_reason
)
SELECT s.country_code, count(*) AS decisions,
       count(*) FILTER (WHERE NOT accepted) AS overrides,
       round(avg(CASE WHEN NOT accepted THEN 1 ELSE 0 END), 3) AS override_rate,
       any_value(r.override_reason) AS top_reason,
       round(any_value(r.n) * 1.0 / nullif(count(*) FILTER (WHERE NOT accepted), 0), 3) AS top_reason_share
FROM s LEFT JOIN reasons r ON r.country_code = s.country_code AND r.rk = 1
GROUP BY s.country_code HAVING count(*) >= 5 ORDER BY override_rate DESC, s.country_code;

CREATE OR REPLACE TABLE dp_reasons AS
SELECT CASE WHEN country_code IN (SELECT country_code FROM dp_by_country WHERE override_rate > 0.40) THEN 'Countries with override rate > 40%' ELSE 'All other countries' END AS country_group,
       override_reason, count(*) AS overrides
FROM recommendations WHERE rec_type = 'site_selection' AND NOT accepted GROUP BY ALL ORDER BY 1, 3 DESC, 2;

CREATE OR REPLACE TABLE dp_by_year AS
SELECT year(decision_date) AS decision_year, rec_type, count(*) AS decisions,
       round(avg(CASE WHEN accepted THEN 1 ELSE 0 END), 3) AS acceptance_rate
FROM recommendations WHERE decision_date IS NOT NULL GROUP BY ALL HAVING count(*) >= 5 ORDER BY 1, 2;

CREATE OR REPLACE TABLE dp_allocation_reasons AS
SELECT override_reason, count(*) AS overrides FROM recommendations
WHERE rec_type = 'country_allocation' AND NOT accepted GROUP BY 1 ORDER BY 2 DESC;
