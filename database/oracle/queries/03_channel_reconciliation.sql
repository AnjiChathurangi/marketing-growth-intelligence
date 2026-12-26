SELECT

    COUNT(*) AS total_channels,

    SUM(lead_count) AS total_leads,

    SUM(customer_count) AS total_customers,

    SUM(spend_cents) / 100 AS spend_usd,

    SUM(revenue_cents) / 100 AS revenue_usd,

    CASE

        WHEN COUNT(*) = 10

        AND SUM(lead_count) = 15000

        AND SUM(customer_count) = 2500

        AND SUM(spend_cents) = 72703995

        AND SUM(revenue_cents) = 1568550100

        THEN 'PASS'

        ELSE 'FAIL'

    END AS reconciliation_status

FROM im_channel_performance;