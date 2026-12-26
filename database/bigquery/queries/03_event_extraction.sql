-- ==========================================
-- GA4 EVENT-LEVEL EXTRACTION
-- ==========================================

SELECT

    PARSE_DATE(
        '%Y%m%d',
        event_date
    ) AS event_date,

    TIMESTAMP_MICROS(
        event_timestamp
    ) AS event_time_utc,

    user_pseudo_id,

    event_name,

    (
        SELECT
            MAX(parameter.value.int_value)

        FROM
            UNNEST(event_params) AS parameter

        WHERE
            parameter.key = 'ga_session_id'

    ) AS session_id,

    (
        SELECT
            MAX(parameter.value.string_value)

        FROM
            UNNEST(event_params) AS parameter

        WHERE
            parameter.key = 'page_location'

    ) AS page_location,

    (
        SELECT
            MAX(parameter.value.string_value)

        FROM
            UNNEST(event_params) AS parameter

        WHERE
            parameter.key = 'page_title'

    ) AS page_title,

    (
        SELECT
            MAX(parameter.value.int_value)

        FROM
            UNNEST(event_params) AS parameter

        WHERE
            parameter.key = 'engagement_time_msec'

    ) AS engagement_time_ms,

    device.category AS device_category,

    device.operating_system AS operating_system,

    geo.country AS country,

    traffic_source.source AS first_user_source,

    traffic_source.medium AS first_user_medium,

    ecommerce.transaction_id AS transaction_id,

    ecommerce.purchase_revenue_in_usd
        AS purchase_revenue_usd

FROM
    `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`

WHERE
    _TABLE_SUFFIX = '20210101'

ORDER BY
    event_time_utc

LIMIT 100;