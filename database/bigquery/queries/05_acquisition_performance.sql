-- ==========================================
-- FIRST-USER ACQUISITION PERFORMANCE
-- ==========================================

WITH acquisition_data AS (

    SELECT

        COALESCE(
            NULLIF(traffic_source.source, ''),
            'unknown'
        ) AS acquisition_source,

        COALESCE(
            NULLIF(traffic_source.medium, ''),
            'unknown'
        ) AS acquisition_medium,

        user_pseudo_id,

        event_name,

        ecommerce.purchase_revenue_in_usd
            AS purchase_revenue

    FROM
        `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`

    WHERE
        _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'

),

channel_metrics AS (

    SELECT

        acquisition_source,

        acquisition_medium,

        COUNT(*) AS total_events,

        COUNT(
            DISTINCT user_pseudo_id
        ) AS users,

        COUNTIF(
            event_name = 'session_start'
        ) AS session_start_events,

        COUNTIF(
            event_name = 'purchase'
        ) AS purchase_events,

        COUNT(

            DISTINCT IF(
                event_name = 'purchase',
                user_pseudo_id,
                NULL
            )

        ) AS purchasing_users,

        SUM(

            IF(
                event_name = 'purchase',
                COALESCE(purchase_revenue, 0),
                0
            )

        ) AS revenue_usd

    FROM acquisition_data

    GROUP BY
        acquisition_source,
        acquisition_medium

)

SELECT

    acquisition_source,

    acquisition_medium,

    total_events,

    users,

    session_start_events,

    purchasing_users,

    purchase_events,

    ROUND(
        revenue_usd, 2
    ) AS revenue_usd,

    ROUND(

        SAFE_DIVIDE(
            purchasing_users,
            users
        ) * 100,

        2

    ) AS user_conversion_pct,

    ROUND(

        SAFE_DIVIDE(
            revenue_usd,
            users
        ),

        2

    ) AS revenue_per_user,

    ROUND(

        SAFE_DIVIDE(
            revenue_usd,
            SUM(revenue_usd) OVER ()
        ) * 100,

        2

    ) AS revenue_share_pct,

    DENSE_RANK() OVER (

        ORDER BY revenue_usd DESC

    ) AS revenue_rank

FROM channel_metrics

ORDER BY revenue_rank;