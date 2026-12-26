-- ==========================================
-- DEVICE PERFORMANCE ANALYTICS
-- ==========================================

WITH device_metrics AS (

    SELECT

        COALESCE(
            device.category,
            'unknown'
        ) AS device_category,

        COUNT(*) AS total_events,

        COUNT(
            DISTINCT user_pseudo_id
        ) AS users,

        COUNTIF(
            event_name = 'session_start'
        ) AS session_start_events,

        COUNTIF(
            event_name = 'view_item'
        ) AS product_views,

        COUNTIF(
            event_name = 'add_to_cart'
        ) AS cart_additions,

        COUNTIF(
            event_name = 'begin_checkout'
        ) AS checkout_events,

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
                COALESCE(
                    ecommerce.purchase_revenue_in_usd,
                    0
                ),
                0
            )

        ) AS revenue_usd

    FROM
        `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`

    WHERE
        _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'

    GROUP BY device_category

)

SELECT

    * EXCEPT(revenue_usd),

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

    ) AS revenue_share_pct

FROM device_metrics

ORDER BY revenue_usd DESC;