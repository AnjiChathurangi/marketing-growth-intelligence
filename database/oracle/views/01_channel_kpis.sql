CREATE OR REPLACE VIEW vw_im_channel_kpis AS

SELECT

    channel_id,

    channel_name,

    spend_cents / 100 AS spend_usd,

    revenue_cents / 100 AS revenue_usd,

    allocated_budget_cents / 100 AS budget_usd,

    lead_count,

    customer_count,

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

        spend_cents

        / NULLIF(allocated_budget_cents, 0)

        * 100,

        2

    ) AS budget_utilization_pct

FROM im_channel_performance;