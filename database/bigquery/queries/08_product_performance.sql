-- ==========================================
-- PRODUCT-LEVEL ECOMMERCE ANALYTICS
-- ==========================================

WITH product_data AS (

    SELECT

        COALESCE(
            item.item_id,
            'unknown'
        ) AS product_id,

        COALESCE(
            item.item_name,
            'unknown'
        ) AS product_name,

        COALESCE(
            item.item_category,
            'unknown'
        ) AS product_category,

        user_pseudo_id,

        item.quantity AS quantity,

        item.item_revenue_in_usd AS item_revenue

    FROM
        `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`

    CROSS JOIN
        UNNEST(items) AS item

    WHERE
        _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'

        AND event_name = 'purchase'

),

product_metrics AS (

    SELECT

        product_id,

        product_name,

        product_category,

        COUNT(*) AS purchase_item_rows,

        COUNT(
            DISTINCT user_pseudo_id
        ) AS purchasing_users,

        SUM(
            COALESCE(quantity, 0)
        ) AS units_sold,

        SUM(
            COALESCE(item_revenue, 0)
        ) AS item_revenue_usd,

        COUNTIF(
            item_revenue IS NULL
        ) AS missing_revenue_rows

    FROM product_data

    GROUP BY

        product_id,
        product_name,
        product_category

)

SELECT

    * EXCEPT(item_revenue_usd),

    ROUND(
        item_revenue_usd, 2
    ) AS item_revenue_usd,

    ROUND(

        SAFE_DIVIDE(
            item_revenue_usd,
            SUM(item_revenue_usd) OVER ()
        ) * 100,

        2

    ) AS revenue_share_pct,

    DENSE_RANK() OVER (

        ORDER BY item_revenue_usd DESC

    ) AS revenue_rank,

    DENSE_RANK() OVER (

        PARTITION BY product_category

        ORDER BY item_revenue_usd DESC

    ) AS category_rank

FROM product_metrics

ORDER BY revenue_rank;