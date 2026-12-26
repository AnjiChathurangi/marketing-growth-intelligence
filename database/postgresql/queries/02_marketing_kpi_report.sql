-- ============================================================
-- 01. Executive marketing summary
-- ============================================================

SELECT

    COUNT(*) AS channels,

    ROUND(SUM(spend_usd), 2)
        AS total_spend_usd,

    SUM(leads) AS total_leads,

    SUM(opportunities) AS total_opportunities,

    SUM(customers) AS total_customers,

    ROUND(SUM(collected_usd), 2)
        AS total_collected_usd,

    ROUND(
        100.0 * SUM(customers)
        / NULLIF(SUM(leads), 0),
        2
    ) AS overall_conversion_pct,

    ROUND(
        SUM(spend_usd)
        / NULLIF(SUM(leads), 0),
        2
    ) AS overall_cpl_usd

FROM analytics.v_channel_kpis;


-- ============================================================
-- 02. Channel performance ranking
-- ============================================================

SELECT

    cash_rank,
    channel,

    ROUND(spend_usd, 2) AS spend_usd,

    leads,
    opportunities,
    customers,

    conversion_pct,
    cpl_usd,

    ROUND(collected_usd, 2) AS collected_usd,

    collection_multiple

FROM analytics.v_channel_kpis

ORDER BY cash_rank;


-- ============================================================
-- 03. Marketing budget reconciliation
-- ============================================================

SELECT

    COUNT(*) AS channel_months,

    ROUND(SUM(budget_usd), 2)
        AS total_budget_usd,

    ROUND(SUM(spend_usd), 2)
        AS total_spend_usd,

    ROUND(SUM(remaining_usd), 2)
        AS remaining_budget_usd,

    COUNT(*) FILTER (
        WHERE remaining_usd < 0
    ) AS over_budget_months,

    SUM(impressions) AS total_impressions,

    SUM(clicks) AS total_clicks,

    ROUND(
        100.0 * SUM(clicks)
        / NULLIF(SUM(impressions), 0),
        2
    ) AS overall_ctr_pct

FROM analytics.v_channel_month;


-- ============================================================
-- 04. Identify overspending channels
-- ============================================================

SELECT

    channel,

    COUNT(*) AS months_over_budget,

    ROUND(
        SUM(ABS(remaining_usd)),
        2
    ) AS excess_spend_usd,

    ROUND(
        AVG(utilization_pct),
        2
    ) AS avg_over_budget_utilization_pct

FROM analytics.v_channel_month

WHERE remaining_usd < 0

GROUP BY channel

ORDER BY excess_spend_usd DESC;


-- ============================================================
-- 05. Lead and sales pipeline
-- ============================================================

SELECT

    COUNT(*) AS total_leads,

    COUNT(opportunity_id)
        AS total_opportunities,

    COUNT(*) FILTER (
        WHERE status = 'won'
    ) AS won_opportunities,

    COUNT(*) FILTER (
        WHERE status = 'lost'
    ) AS lost_opportunities,

    COUNT(*) FILTER (
        WHERE status = 'open'
    ) AS open_opportunities,

    COUNT(customer_id)
        AS total_customers,

    ROUND(

        100.0 * COUNT(opportunity_id)
        / NULLIF(COUNT(*), 0),

        2

    ) AS lead_to_opportunity_pct,

    ROUND(

        100.0 * COUNT(customer_id)
        / NULLIF(COUNT(opportunity_id), 0),

        2

    ) AS opportunity_to_customer_pct

FROM analytics.v_lead_outcomes;


-- ============================================================
-- 06. Monthly growth and recurring revenue
-- ============================================================

SELECT

    month,

    ROUND(spend_usd, 2) AS spend_usd,

    new_leads,
    new_customers,
    active_end,

    ROUND(mrr_usd, 2) AS mrr_usd,

    ROUND(invoiced_usd, 2) AS invoiced_usd,

    ROUND(collected_usd, 2) AS collected_usd,

    ROUND(unpaid_usd, 2) AS unpaid_usd,

    collection_growth_pct,
    rolling_3m_usd

FROM analytics.v_monthly_performance

ORDER BY month DESC;


-- ============================================================
-- 07. Financial reconciliation
-- ============================================================

SELECT

    COUNT(*) AS total_months,

    SUM(new_leads) AS total_leads,

    SUM(new_customers) AS total_customers,

    ROUND(SUM(invoiced_usd), 2)
        AS total_invoiced_usd,

    ROUND(SUM(collected_usd), 2)
        AS total_collected_usd,

    ROUND(SUM(unpaid_usd), 2)
        AS total_unpaid_usd,

    ROUND(

        100.0 * SUM(collected_usd)
        / NULLIF(SUM(invoiced_usd), 0),

        2

    ) AS collection_rate_pct,

    CASE

        WHEN SUM(invoiced_usd)
            = SUM(collected_usd) + SUM(unpaid_usd)

        THEN 'PASS'

        ELSE 'FAIL'

    END AS reconciliation_status

FROM analytics.v_monthly_performance;


-- ============================================================
-- 08. Marketing channel revenue contribution
-- ============================================================

SELECT

    channel,

    ROUND(collected_usd, 2)
        AS collected_usd,

    ROUND(

        100.0 * collected_usd
        / NULLIF(
            SUM(collected_usd) OVER (),
            0
        ),

        2

    ) AS collection_share_pct,

    ROUND(

        100.0 * spend_usd
        / NULLIF(
            SUM(spend_usd) OVER (),
            0
        ),

        2

    ) AS spend_share_pct,

    conversion_pct,
    cash_rank

FROM analytics.v_channel_kpis

ORDER BY cash_rank;

