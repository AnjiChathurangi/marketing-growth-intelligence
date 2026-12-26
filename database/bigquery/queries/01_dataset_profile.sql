-- ==========================================
-- GA4 DATASET PROFILING
-- Google Merchandise Store
-- ==========================================

SELECT

    MIN(
        PARSE_DATE('%Y%m%d', event_date)
    ) AS start_date,

    MAX(
        PARSE_DATE('%Y%m%d', event_date)
    ) AS end_date,

    COUNT(
        DISTINCT event_date
    ) AS total_days,

    COUNT(*) AS total_events,

    COUNT(
        DISTINCT event_name
    ) AS unique_event_types,

    COUNT(
        DISTINCT user_pseudo_id
    ) AS unique_user_ids,

    COUNTIF(
        user_pseudo_id IS NULL
    ) AS missing_user_ids,

    COUNTIF(
        event_name IS NULL
    ) AS missing_event_names,

    COUNTIF(
        event_name = 'purchase'
    ) AS purchase_events,

    COUNTIF(
        event_name = 'session_start'
    ) AS session_start_events,

    ROUND(

        SUM(
            IF(
                event_name = 'purchase',
                ecommerce.purchase_revenue_in_usd,
                0
            )
        ),

        2

    ) AS purchase_revenue_usd

FROM
    `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`

WHERE
    _TABLE_SUFFIX BETWEEN '20201101' AND '20210131';