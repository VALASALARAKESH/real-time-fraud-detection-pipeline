-- Proposed Snowflake tables (not deployed or executed).
-- Assumes one canonical row per transaction, latest adjudicated outcome as of a fixed cutoff,
-- and explicit binary model prediction for matured evaluated outcomes.
-- decision_fact(transaction_id, decided_at, decision, latency_ms, degraded, model_version)
-- evaluation_fact(transaction_id, cohort_date, model_version, predicted_fraud, confirmed_fraud, label_mature)

SELECT TO_DATE(decided_at) AS decision_date, COUNT(*) AS requests,
       COUNT_IF(decision = 'REVIEW') AS review_count,
       COUNT_IF(degraded) AS degraded_count,
       PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY latency_ms) AS p99_ms
FROM decision_fact GROUP BY 1 ORDER BY 1;

SELECT cohort_date, model_version, COUNT(*) AS evaluated_count,
       COUNT_IF(confirmed_fraud AND NOT predicted_fraud) / NULLIF(COUNT_IF(confirmed_fraud),0) AS false_negative_rate,
       COUNT_IF(NOT confirmed_fraud AND predicted_fraud) / NULLIF(COUNT_IF(NOT confirmed_fraud),0) AS false_positive_rate
FROM evaluation_fact
WHERE label_mature AND predicted_fraud IS NOT NULL AND confirmed_fraud IS NOT NULL
GROUP BY 1,2 ORDER BY 1,2;
-- Coverage and selection bias must be reported separately; these rates only describe evaluated rows.
