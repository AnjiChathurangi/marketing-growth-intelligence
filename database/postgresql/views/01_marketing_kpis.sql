BEGIN;

CREATE SCHEMA IF NOT EXISTS analytics;

-- Monthly marketing channel performance

CREATE OR REPLACE VIEW analytics.v_channel_month AS

WITH delivery AS (

    SELECT
        month,
        channel_id,

        SUM(spend_cents) AS spend,
        SUM(impressions) AS impressions,
        SUM(clicks) AS clicks

    FROM marketing.campaign_daily_performance

    GROUP BY
        month,
        channel_id
)

SELECT

    b.month,
    b.channel_id,
    m.channel,

    b.budget_cents / 100.0 AS budget_usd,

    COALESCE(d.spend, 0) / 100.0 AS spend_usd,

    (
        b.budget_cents - COALESCE(d.spend, 0)
    ) / 100.0 AS remaining_usd,

    COALESCE(d.impressions, 0) AS impressions,

    COALESCE(d.clicks, 0) AS clicks,

    ROUND(
        100.0 * d.clicks
        / NULLIF(d.impressions, 0),
        2
    ) AS ctr_pct,

    ROUND(
        100.0 * d.spend
        / NULLIF(b.budget_cents, 0),
        2
    ) AS utilization_pct

FROM marketing.marketing_budgets b

JOIN marketing.marketing_channels m
    USING (channel_id)

LEFT JOIN delivery d
    USING (month, channel_id);

-- Lead-to-customer outcomes

CREATE OR REPLACE VIEW analytics.v_lead_outcomes AS

WITH cash AS (

    SELECT

        s.customer_id,

        SUM(p.paid_cents) / 100.0
            AS collected_usd

    FROM marketing.subscriptions s

    JOIN marketing.payments p
        USING (subscription_id)

    GROUP BY
        s.customer_id
)

SELECT

    l.lead_id,
    l.visitor_id,
    l.rep_id,
    l.service_id,
    l.created_at,

    w.channel_id,
    w.device,

    o.opportunity_id,
    o.status,

    c.customer_id,
    c.customer_since,

    COALESCE(x.collected_usd, 0)
        AS collected_usd

FROM marketing.leads l

JOIN marketing.website_sessions w
    USING (session_id)

LEFT JOIN marketing.opportunities o
    USING (lead_id)

LEFT JOIN marketing.customers c
    USING (opportunity_id)

LEFT JOIN cash x
    USING (customer_id);


-- Marketing channel KPIs

CREATE OR REPLACE VIEW analytics.v_channel_kpis AS

WITH costs AS (

    SELECT

        channel_id,
        channel,

        SUM(spend_usd) AS spend_usd

    FROM analytics.v_channel_month

    GROUP BY
        channel_id,
        channel

),

outcomes AS (

    SELECT

        channel_id,

        COUNT(*) AS leads,

        COUNT(opportunity_id) AS opportunities,

        COUNT(customer_id) AS customers,

        SUM(collected_usd) AS collected_usd

    FROM analytics.v_lead_outcomes

    GROUP BY channel_id
)

SELECT

    c.channel_id,
    c.channel,
    c.spend_usd,

    o.leads,
    o.opportunities,
    o.customers,
    o.collected_usd,

    ROUND(
        100.0 * o.customers
        / NULLIF(o.leads, 0),
        2
    ) AS conversion_pct,

    ROUND(
        c.spend_usd
        / NULLIF(o.leads, 0),
        2
    ) AS cpl_usd,

    ROUND(
        o.collected_usd
        / NULLIF(c.spend_usd, 0),
        2
    ) AS collection_multiple,

    DENSE_RANK() OVER (
        ORDER BY o.collected_usd DESC NULLS LAST
    ) AS cash_rank

FROM costs c

LEFT JOIN outcomes o
    USING (channel_id);


-- Monthly recurring revenue

CREATE OR REPLACE VIEW analytics.v_subscription_month AS

WITH months AS (

    SELECT DISTINCT
        month

    FROM marketing.marketing_budgets
)

SELECT

    m.month,

    COUNT(s.subscription_id) AS active_end,

    COALESCE(
        SUM(s.monthly_cents),
        0
    ) / 100.0 AS mrr_usd

FROM months m

LEFT JOIN marketing.subscriptions s

    ON s.start_at < m.month + INTERVAL '1 month'

    AND (
        s.cancelled_at IS NULL

        OR s.cancelled_at >=
            m.month + INTERVAL '1 month'
    )

GROUP BY
    m.month;

-- Monthly business performance

CREATE OR REPLACE VIEW analytics.v_monthly_performance AS

WITH spend AS (

    SELECT

        month,

        SUM(spend_usd) AS spend_usd

    FROM analytics.v_channel_month

    GROUP BY month

),

leads AS (

    SELECT

        DATE_TRUNC('month', created_at)::date
            AS month,

        COUNT(*) AS new_leads

    FROM marketing.leads

    GROUP BY 1

),

customers AS (

    SELECT

        DATE_TRUNC('month', customer_since)::date
            AS month,

        COUNT(*) AS new_customers

    FROM marketing.customers

    GROUP BY 1

),

payments AS (

    SELECT

        DATE_TRUNC('month', due_at)::date
            AS month,

        SUM(monthly_cents) / 100.0
            AS invoiced_usd,

        SUM(paid_cents) / 100.0
            AS collected_usd,

        SUM(monthly_cents - paid_cents) / 100.0
            AS unpaid_usd

    FROM marketing.payments

    GROUP BY 1

),

totals AS (

    SELECT

        s.month,
        s.spend_usd,

        COALESCE(l.new_leads, 0)
            AS new_leads,

        COALESCE(c.new_customers, 0)
            AS new_customers,

        COALESCE(p.invoiced_usd, 0)
            AS invoiced_usd,

        COALESCE(p.collected_usd, 0)
            AS collected_usd,

        COALESCE(p.unpaid_usd, 0)
            AS unpaid_usd,

        a.active_end,
        a.mrr_usd

    FROM spend s

    LEFT JOIN leads l
        USING (month)

    LEFT JOIN customers c
        USING (month)

    LEFT JOIN payments p
        USING (month)

    JOIN analytics.v_subscription_month a
        USING (month)

),

history AS (

    SELECT

        *,

        LAG(collected_usd) OVER (
            ORDER BY month
        ) AS previous_usd

    FROM totals
)

SELECT

    *,

    ROUND(

        100 * (
            collected_usd - previous_usd
        )

        / NULLIF(previous_usd, 0),

        2

    ) AS collection_growth_pct,

    ROUND(

        AVG(collected_usd) OVER (

            ORDER BY month

            ROWS BETWEEN
                2 PRECEDING
                AND CURRENT ROW
        ),

        2

    ) AS rolling_3m_usd

FROM history;

COMMIT;

