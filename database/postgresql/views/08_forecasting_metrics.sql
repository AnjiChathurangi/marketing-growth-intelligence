BEGIN;

CREATE OR REPLACE VIEW analytics.v_forecasting_monthly AS

WITH traffic AS (

    SELECT

        DATE_TRUNC(

            'month',

            started_at

        )::DATE AS month,

        COUNT(*) AS sessions,

        COUNT(DISTINCT visitor_id)
            AS monthly_visitors

    FROM marketing.website_sessions

    GROUP BY 1

),

pipeline AS (

    SELECT

        DATE_TRUNC(

            'month',

            opened_at

        )::DATE AS month,

        COUNT(*) AS opportunities

    FROM marketing.opportunities

    GROUP BY 1
)

SELECT

    m.month,

    COALESCE(t.sessions, 0)
        AS sessions,

    COALESCE(t.monthly_visitors, 0)
        AS monthly_visitors,

    m.new_leads,

    COALESCE(p.opportunities, 0)
        AS opportunities,

    m.new_customers,

    m.spend_usd,

    m.invoiced_usd,

    m.collected_usd,

    m.unpaid_usd,

    m.active_end,

    m.mrr_usd,

    EXTRACT(

        YEAR FROM m.month

    )::INTEGER AS calendar_year,

    EXTRACT(

        MONTH FROM m.month

    )::INTEGER AS calendar_month,

    EXTRACT(

        QUARTER FROM m.month

    )::INTEGER AS calendar_quarter

FROM analytics.v_monthly_performance m

LEFT JOIN traffic t

    USING (month)

LEFT JOIN pipeline p

    USING (month);

COMMIT;