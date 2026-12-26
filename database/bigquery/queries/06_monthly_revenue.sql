-- ==========================================
-- MONTHLY ECOMMERCE PERFORMANCE
-- ==========================================

WITH monthly_data AS (

    SELECT

        DATE_TRUNC(

            PARSE_DATE('%Y%m%d', event_date),

            MONTH

        ) AS month_start,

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

    GROUP BY month_start

),

monthly_comparison AS (

    SELECT

        *,

        LAG(revenue_usd) OVER (

            ORDER BY month_start

        ) AS previous_month_revenue,

        LAG(purchase_events) OVER (

            ORDER BY month_start

        ) AS previous_month_purchases

    FROM monthly_data

)

SELECT

    * EXCEPT(
        revenue_usd,
        previous_month_revenue
    ),

    ROUND(
        revenue_usd, 2
    ) AS revenue_usd,

    ROUND(
        previous_month_revenue, 2
    ) AS previous_month_revenue,

    ROUND(

        SAFE_DIVIDE(

            revenue_usd - previous_month_revenue,

            previous_month_revenue

        ) * 100,

        2

    ) AS revenue_growth_pct,

    ROUND(

        SAFE_DIVIDE(

            purchase_events - previous_month_purchases,

            previous_month_purchases

        ) * 100,

        2

    ) AS purchase_growth_pct,

    ROUND(

        SAFE_DIVIDE(
            revenue_usd,
            purchase_events
        ),

        2

    ) AS revenue_per_purchase_event,

    ROUND(

        SAFE_DIVIDE(
            purchasing_users,
            users
        ) * 100,

        2

    ) AS user_conversion_pct

FROM monthly_comparison

ORDER BY month_start;