-- ==========================================
-- SEQUENTIAL SESSION-LEVEL CUSTOMER FUNNEL
-- ==========================================

WITH raw_events AS (

    SELECT

        user_pseudo_id,

        event_timestamp,

        event_name,

        (

            SELECT MAX(
                parameter.value.int_value
            )

            FROM UNNEST(event_params) AS parameter

            WHERE parameter.key = 'ga_session_id'

        ) AS session_id

    FROM
        `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`

    WHERE
        _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'

        AND event_name IN (

            'view_item',
            'add_to_cart',
            'begin_checkout',
            'purchase'

        )

),

valid_events AS (

    SELECT *

    FROM raw_events

    WHERE user_pseudo_id IS NOT NULL

        AND session_id IS NOT NULL

),

product_views AS (

    SELECT

        user_pseudo_id,

        session_id,

        MIN(event_timestamp) AS view_time

    FROM valid_events

    WHERE event_name = 'view_item'

    GROUP BY
        user_pseudo_id,
        session_id

),

cart_events AS (

    SELECT

        v.user_pseudo_id,

        v.session_id,

        v.view_time,

        MIN(e.event_timestamp) AS cart_time

    FROM product_views AS v

    LEFT JOIN valid_events AS e

        ON v.user_pseudo_id = e.user_pseudo_id

        AND v.session_id = e.session_id

        AND e.event_name = 'add_to_cart'

        AND e.event_timestamp > v.view_time

    GROUP BY
        v.user_pseudo_id,
        v.session_id,
        v.view_time

),

checkout_events AS (

    SELECT

        c.user_pseudo_id,

        c.session_id,

        c.cart_time,

        MIN(e.event_timestamp) AS checkout_time

    FROM cart_events AS c

    LEFT JOIN valid_events AS e

        ON c.user_pseudo_id = e.user_pseudo_id

        AND c.session_id = e.session_id

        AND e.event_name = 'begin_checkout'

        AND e.event_timestamp > c.cart_time

    GROUP BY
        c.user_pseudo_id,
        c.session_id,
        c.cart_time

),

purchase_events AS (

    SELECT

        c.user_pseudo_id,

        c.session_id,

        c.cart_time,

        c.checkout_time,

        MIN(e.event_timestamp) AS purchase_time

    FROM checkout_events AS c

    LEFT JOIN valid_events AS e

        ON c.user_pseudo_id = e.user_pseudo_id

        AND c.session_id = e.session_id

        AND e.event_name = 'purchase'

        AND e.event_timestamp > c.checkout_time

    GROUP BY
        c.user_pseudo_id,
        c.session_id,
        c.cart_time,
        c.checkout_time

),

funnel_counts AS (

    SELECT

        COUNT(*) AS product_sessions,

        COUNT(cart_time) AS cart_sessions,

        COUNT(checkout_time) AS checkout_sessions,

        COUNT(purchase_time) AS purchase_sessions

    FROM purchase_events

),

funnel_stages AS (

    SELECT
        1 AS step,
        'View Product' AS stage,
        product_sessions AS sessions

    FROM funnel_counts

    UNION ALL

    SELECT
        2,
        'Add to Cart',
        cart_sessions

    FROM funnel_counts

    UNION ALL

    SELECT
        3,
        'Begin Checkout',
        checkout_sessions

    FROM funnel_counts

    UNION ALL

    SELECT
        4,
        'Purchase',
        purchase_sessions

    FROM funnel_counts

),

funnel_metrics AS (

    SELECT

        *,

        LEAD(sessions) OVER (

            ORDER BY step

        ) AS next_stage_sessions,

        FIRST_VALUE(sessions) OVER (

            ORDER BY step

        ) AS initial_sessions

    FROM funnel_stages

)

SELECT

    step,

    stage,

    sessions,

    next_stage_sessions,

    sessions - next_stage_sessions
        AS abandoned_sessions,

    ROUND(

        SAFE_DIVIDE(
            next_stage_sessions,
            sessions
        ) * 100,

        2

    ) AS conversion_rate_pct,

    ROUND(

        SAFE_DIVIDE(

            sessions - next_stage_sessions,

            sessions

        ) * 100,

        2

    ) AS abandonment_rate_pct,

    ROUND(

        SAFE_DIVIDE(
            sessions,
            initial_sessions
        ) * 100,

        2

    ) AS retention_from_start_pct

FROM funnel_metrics

ORDER BY step;