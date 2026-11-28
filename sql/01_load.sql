-- 01_load.sql - load public (CTIS) and simulated product data into DuckDB.
-- Run from the repository root: python src/run_sql.py

CREATE OR REPLACE TABLE ctis_trials AS SELECT * FROM read_csv_auto('data/processed/ctis_trials.csv', header = true);
CREATE OR REPLACE TABLE ctis_trial_countries AS SELECT * FROM read_csv_auto('data/processed/ctis_trial_countries.csv', header = true);
CREATE OR REPLACE TABLE ctis_country_decisions AS SELECT * FROM read_csv_auto('data/processed/ctis_country_decisions.csv', header = true);

CREATE OR REPLACE TABLE studies AS SELECT * FROM read_csv_auto('data/simulated/studies.csv', header = true);
CREATE OR REPLACE TABLE milestones AS SELECT * FROM read_csv_auto('data/simulated/milestones.csv', header = true);
CREATE OR REPLACE TABLE recommendations AS SELECT * FROM read_csv_auto('data/simulated/recommendations.csv', header = true);
CREATE OR REPLACE TABLE feedback AS SELECT * FROM read_csv_auto('data/simulated/feedback.csv', header = true);
CREATE OR REPLACE TABLE releases AS SELECT * FROM read_csv_auto('data/simulated/releases.csv', header = true);
CREATE OR REPLACE TABLE definitions_log AS SELECT * FROM read_csv_auto('data/simulated/definitions_log.csv', header = true);
CREATE OR REPLACE TABLE users AS SELECT * FROM read_csv_auto('data/simulated/users.csv', header = true);

CREATE OR REPLACE TABLE load_summary AS
SELECT 'ctis_trials' AS table_name, count(*) AS n_rows FROM ctis_trials UNION ALL
SELECT 'studies', count(*) FROM studies UNION ALL
SELECT 'milestones', count(*) FROM milestones UNION ALL
SELECT 'recommendations', count(*) FROM recommendations UNION ALL
SELECT 'feedback', count(*) FROM feedback UNION ALL
SELECT 'releases', count(*) FROM releases;
