-- Run only in BigQuery. Inspect the estimated bytes before execution.
SELECT event_name, COUNT(*) AS event_count,
       COUNT(DISTINCT user_pseudo_id) AS distinct_pseudonymous_ids
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_20210101`
GROUP BY event_name
ORDER BY event_count DESC;
