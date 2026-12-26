-- ==========================================
-- MARKETING PERFORMANCE EXTRACT FOR ORACLE
-- ==========================================

WITH spend AS (

    SELECT

        channel_id,

        SUM(spend_cents) AS cost

    FROM marketing.campaign_daily_performance

    GROUP BY channel_id

),

funnel AS (

    SELECT

        s.channel_id,

        COUNT(
            DISTINCT l.lead_id
        ) AS leads,

        COUNT(
            DISTINCT c.customer_id
        ) AS customers,

        SUM(
            p.paid_cents
        ) AS collected

    FROM marketing.leads l

    INNER JOIN marketing.website_sessions s

        ON s.session_id = l.session_id

    LEFT JOIN marketing.opportunities o

        ON o.lead_id = l.lead_id

    LEFT JOIN marketing.customers c

        ON c.opportunity_id = o.opportunity_id

    LEFT JOIN marketing.subscriptions b

        ON b.customer_id = c.customer_id

    LEFT JOIN marketing.payments p

        ON p.subscription_id = b.subscription_id

    GROUP BY s.channel_id

)

SELECT

    m.channel_id,

    m.channel AS channel_name,

    COALESCE(
        spend.cost,
        0
    ) AS spend_cents,

    f.leads AS lead_count,

    f.customers AS customer_count,

    COALESCE(
        f.collected,
        0
    ) AS revenue_cents

FROM marketing.marketing_channels m

LEFT JOIN spend

    USING(channel_id)

INNER JOIN funnel f

    USING(channel_id)

ORDER BY m.channel_id;