-- 05_feedback_triage.sql - feedback volumes, categories, response times, duplicates and release effects.

CREATE OR REPLACE TABLE fb_by_category AS
SELECT category, count(*) AS items,
       round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct_items,
       median(date_diff('day', received_date, first_response_date)) AS median_days_to_first_response,
       median(date_diff('day', received_date, resolution_date)) AS median_days_to_resolution,
       count(*) FILTER (WHERE status = 'Open') AS open_items,
       round(100.0 * count(*) FILTER (WHERE reported_severity = 'Critical') / count(*), 1) AS pct_reported_critical
FROM feedback GROUP BY 1 ORDER BY items DESC;

CREATE OR REPLACE TABLE fb_monthly AS
SELECT date_trunc('month', received_date) AS month, product, category, count(*) AS items
FROM feedback GROUP BY ALL ORDER BY 1, 2, 3;

CREATE OR REPLACE TABLE fb_by_channel AS
SELECT channel, count(*) AS items, round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct_items
FROM feedback GROUP BY 1 ORDER BY 2 DESC;

-- Days since the latest release of the same product (window function over the release calendar)
CREATE OR REPLACE TABLE fb_with_release AS
SELECT f.*, r.version AS last_version, r.release_date AS last_release_date,
       date_diff('day', r.release_date, f.received_date) AS days_since_release
FROM feedback f
ASOF LEFT JOIN releases r ON f.product = r.product AND f.received_date >= r.release_date;

-- Average items per release and week after release (weeks 0-11)
CREATE OR REPLACE TABLE fb_release_weeks AS
WITH x AS (
    SELECT product, last_version, days_since_release // 7 AS week_after_release, category, text
    FROM fb_with_release WHERE days_since_release BETWEEN 0 AND 83
      AND last_release_date <= DATE '2026-08-01'
)
SELECT week_after_release,
       round(count(*) FILTER (WHERE category = 'how_to') * 1.0 / (SELECT count(*) FROM releases WHERE release_date <= DATE '2026-08-01'), 2) AS how_to_per_release,
       round(count(*) FILTER (WHERE category = 'bug' AND NOT (product = 'Site Selection' AND lower(text) LIKE '%bulk import%')) * 1.0
             / (SELECT count(*) FROM releases WHERE release_date <= DATE '2026-08-01'), 2) AS bugs_per_release_excl_bulk
FROM x GROUP BY 1 ORDER BY 1;

CREATE OR REPLACE TABLE fb_release_effect AS
SELECT category,
       round(avg(CASE WHEN week_after_release < 2 THEN v END), 2) AS per_week_first_2_weeks,
       round(avg(CASE WHEN week_after_release BETWEEN 2 AND 11 THEN v END), 2) AS per_week_weeks_3_to_12,
       round(avg(CASE WHEN week_after_release < 2 THEN v END) / avg(CASE WHEN week_after_release BETWEEN 2 AND 11 THEN v END), 2) AS ratio
FROM (SELECT week_after_release, 'how_to' AS category, how_to_per_release AS v FROM fb_release_weeks
      UNION ALL SELECT week_after_release, 'bug (excl. bulk import)', bugs_per_release_excl_bulk FROM fb_release_weeks)
GROUP BY 1 ORDER BY 1;

-- Clustered bug: Site Selection items mentioning bulk import, by week around each release
CREATE OR REPLACE TABLE fb_bulk_weekly AS
SELECT date_trunc('week', received_date) AS week, count(*) AS bulk_import_items
FROM feedback WHERE product = 'Site Selection' AND lower(text) LIKE '%bulk import%' AND category = 'bug'
GROUP BY 1 ORDER BY 1;

CREATE OR REPLACE TABLE fb_bulk_release AS
SELECT r.product, r.version, r.release_date, r.notes,
       count(f.feedback_id) FILTER (WHERE f.received_date >= r.release_date AND f.received_date < r.release_date + INTERVAL 42 DAY) AS items_6_weeks_after,
       count(f.feedback_id) FILTER (WHERE f.received_date < r.release_date AND f.received_date >= r.release_date - INTERVAL 42 DAY) AS items_6_weeks_before
FROM releases r LEFT JOIN feedback f
  ON f.product = r.product AND f.category = 'bug' AND lower(f.text) LIKE '%bulk import%'
WHERE r.product = 'Site Selection' GROUP BY ALL ORDER BY items_6_weeks_after DESC, r.release_date LIMIT 3;

-- Naive duplicate rule (SQL only): same user, product and category, other channel, within 5 days
CREATE OR REPLACE TABLE fb_naive_duplicates AS
SELECT a.feedback_id AS original_id, b.feedback_id AS duplicate_id, a.product, a.category
FROM feedback a JOIN feedback b
  ON a.user_id = b.user_id AND a.product = b.product AND a.category = b.category AND a.channel <> b.channel
 AND b.received_date BETWEEN a.received_date AND a.received_date + INTERVAL 5 DAY AND a.feedback_id < b.feedback_id
ORDER BY 1, 2;

CREATE OR REPLACE TABLE fb_response AS
SELECT year(received_date) AS year, count(*) AS items,
       median(date_diff('day', received_date, first_response_date)) AS median_days_to_first_response,
       round(100.0 * count(*) FILTER (WHERE date_diff('day', received_date, first_response_date) > 3) / count(*), 1) AS pct_first_response_over_3_days
FROM feedback GROUP BY 1 ORDER BY 1;
