-- ==========================================
-- DAILY CUSTOMER AND SESSION ANALYTICS
-- ==========================================

WITH event_data AS (

    SELECT

        PARSE_DATE(
            '%Y%m%d',
            event_date
        ) AS activity_date,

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

        ecommerce.purchase_revenue_in_usd
            AS purchase_revenue_usd

    FROM
        `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`

    WHERE
        _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'

),

daily_metrics AS (

    SELECT

        activity_date,

        COUNT(*) AS total_events,

        COUNT(
            DISTINCT user_pseudo_id
        ) AS users,

        COUNT(

            DISTINCT CONCAT(

                user_pseudo_id,
                '-',
                CAST(session_id AS STRING)

            )

        ) AS sessions,

        COUNTIF(
            event_name = 'page_view'
        ) AS page_views,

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

                COALESCE(purchase_revenue_usd, 0),

                0

            )

        ) AS revenue_usd

    FROM event_data

    GROUP BY activity_date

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

    ) AS user_purchase_rate_pct,

    ROUND(

        SAFE_DIVIDE(
            revenue_usd,
            sessions
        ),

        2

    ) AS revenue_per_session,

    ROUND(

        SAFE_DIVIDE(
            revenue_usd,
            purchase_events
        ),

        2

    ) AS revenue_per_purchase_event,

    ROUND(

        AVG(revenue_usd) OVER (

            ORDER BY activity_date

            ROWS BETWEEN 6 PRECEDING
            AND CURRENT ROW

        ),

        2

    ) AS rolling_7_day_avg_revenue

FROM daily_metrics

ORDER BY activity_date;