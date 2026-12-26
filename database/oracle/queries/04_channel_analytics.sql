-- ==========================================
-- CHANNEL PERFORMANCE ANALYTICS
-- ==========================================

SELECT

    channel_id,

    channel_name,

    ROUND(
        spend_cents / 100,
        2
    ) AS spend_usd,

    lead_count,

    customer_count,

    ROUND(
        revenue_cents / 100,
        2
    ) AS revenue_usd,

    ROUND(

        customer_count

        / NULLIF(lead_count, 0)

        * 100,

        2

    ) AS conversion_pct,

    ROUND(

        spend_cents

        / NULLIF(lead_count, 0)

        / 100,

        2

    ) AS cost_per_lead,

    ROUND(

        spend_cents

        / NULLIF(customer_count, 0)

        / 100,

        2

    ) AS marketing_cost_per_customer,

    ROUND(

        revenue_cents

        / NULLIF(spend_cents, 0),

        2

    ) AS revenue_to_spend_ratio,

    ROUND(

        revenue_cents

        / SUM(revenue_cents) OVER ()

        * 100,

        2

    ) AS revenue_share_pct,

    DENSE_RANK() OVER (

        ORDER BY revenue_cents DESC

    ) AS revenue_rank

FROM im_channel_performance

ORDER BY revenue_rank;