-- Customer financial profile

BEGIN;

CREATE OR REPLACE VIEW analytics.v_customer_value AS

WITH billing AS (

    SELECT

        p.subscription_id,

        COUNT(*) AS invoices,

        COUNT(*) FILTER (
            WHERE p.failed
        ) AS failed_invoices,

        SUM(p.monthly_cents) AS invoiced_cents,

        SUM(p.paid_cents) AS collected_cents,

        SUM(
            p.monthly_cents - p.paid_cents
        ) AS unpaid_cents,

        MIN(p.due_at) AS first_invoice_at,

        MAX(p.due_at) AS last_invoice_at,

        SUM(p.paid_cents) FILTER (

            WHERE p.due_at <

                DATE_TRUNC('month', s.start_at)

                + INTERVAL '12 months'

        ) AS first_12_month_cents

    FROM marketing.payments p

    JOIN marketing.subscriptions s

        USING (subscription_id)

    GROUP BY

        p.subscription_id
)

SELECT

    c.customer_id,

    c.company_id,

    c.opportunity_id,

    c.customer_since,

    a.lead_id,

    a.channel_id,

    m.channel,

    a.device,

    s.subscription_id,

    s.service_id,

    s.start_at,

    s.cancelled_at,

    DATE_TRUNC(
        'month',
        s.start_at
    )::DATE AS cohort_month,

    CASE

        WHEN s.cancelled_at IS NULL

        THEN 'Active'

        ELSE 'Cancelled'

    END AS subscription_status,

    s.monthly_cents / 100.0
        AS monthly_contract_usd,

    COALESCE(b.invoices, 0)
        AS invoices,

    COALESCE(b.failed_invoices, 0)
        AS failed_invoices,

    COALESCE(b.invoiced_cents, 0) / 100.0
        AS invoiced_usd,

    COALESCE(b.collected_cents, 0) / 100.0
        AS collected_usd,

    COALESCE(b.unpaid_cents, 0) / 100.0
        AS unpaid_usd,

    COALESCE(b.first_12_month_cents, 0) / 100.0
        AS first_12_month_usd,

    b.first_invoice_at,

    b.last_invoice_at,

    ROUND(

        100.0 * COALESCE(b.collected_cents, 0)

        / NULLIF(b.invoiced_cents, 0),

        2

    ) AS collection_rate_pct

FROM marketing.customers c

JOIN marketing.subscriptions s

    USING (customer_id)

JOIN analytics.v_lead_outcomes a

    USING (customer_id)

JOIN marketing.marketing_channels m

    ON m.channel_id = a.channel_id

LEFT JOIN billing b

    USING (subscription_id);

-- Monthly subscription movement

CREATE OR REPLACE VIEW analytics.v_saas_monthly AS

WITH months AS (

    SELECT

        month,

        month + INTERVAL '1 month'
            AS next_month

    FROM analytics.v_monthly_performance

),

movement AS (

    SELECT

        m.month,

        COUNT(*) FILTER (

            WHERE s.start_at < m.month

            AND (

                s.cancelled_at IS NULL

                OR s.cancelled_at >= m.month
            )

        ) AS opening_customers,

        COUNT(*) FILTER (

            WHERE s.start_at >= m.month

            AND s.start_at < m.next_month

        ) AS new_customers,

        COUNT(*) FILTER (

            WHERE s.cancelled_at >= m.month

            AND s.cancelled_at < m.next_month

        ) AS cancelled_customers,

        COUNT(*) FILTER (

            WHERE s.start_at < m.month

            AND s.cancelled_at >= m.month

            AND s.cancelled_at < m.next_month

        ) AS opening_customers_lost,

        COUNT(*) FILTER (

            WHERE s.start_at < m.next_month

            AND (

                s.cancelled_at IS NULL

                OR s.cancelled_at >= m.next_month
            )

        ) AS closing_customers,

        COALESCE(

            SUM(s.monthly_cents) FILTER (

                WHERE s.start_at < m.month

                AND (

                    s.cancelled_at IS NULL

                    OR s.cancelled_at >= m.month
                )
            ),

            0

        ) / 100.0 AS opening_mrr_usd,

        COALESCE(

            SUM(s.monthly_cents) FILTER (

                WHERE s.start_at >= m.month

                AND s.start_at < m.next_month
            ),

            0

        ) / 100.0 AS new_mrr_usd,

        COALESCE(

            SUM(s.monthly_cents) FILTER (

                WHERE s.cancelled_at >= m.month

                AND s.cancelled_at < m.next_month
            ),

            0

        ) / 100.0 AS cancelled_mrr_usd,

        COALESCE(

            SUM(s.monthly_cents) FILTER (

                WHERE s.start_at < m.month

                AND s.cancelled_at >= m.month

                AND s.cancelled_at < m.next_month
            ),

            0

        ) / 100.0 AS opening_mrr_lost_usd,

        COALESCE(

            SUM(s.monthly_cents) FILTER (

                WHERE s.start_at < m.next_month

                AND (

                    s.cancelled_at IS NULL

                    OR s.cancelled_at >= m.next_month
                )
            ),

            0

        ) / 100.0 AS closing_mrr_usd

    FROM months m

    CROSS JOIN marketing.subscriptions s

    GROUP BY m.month
)

SELECT

    *,

    closing_mrr_usd * 12 AS arr_usd,

    ROUND(

        closing_mrr_usd

        / NULLIF(closing_customers, 0),

        2

    ) AS arpa_usd,

    ROUND(

        100.0 * opening_customers_lost

        / NULLIF(opening_customers, 0),

        4

    ) AS customer_churn_pct,

    ROUND(

        100.0 * (

            opening_customers

            - opening_customers_lost
        )

        / NULLIF(opening_customers, 0),

        4

    ) AS customer_retention_pct,

    ROUND(

        100.0 * opening_mrr_lost_usd

        / NULLIF(opening_mrr_usd, 0),

        4

    ) AS revenue_churn_pct,

    ROUND(

        100.0 * (

            opening_mrr_usd

            - opening_mrr_lost_usd
        )

        / NULLIF(opening_mrr_usd, 0),

        4

    ) AS nrr_pct,

    closing_mrr_usd - opening_mrr_usd
        AS net_mrr_change_usd,

    CASE

        WHEN opening_customers

            + new_customers

            - cancelled_customers

            = closing_customers

        THEN 'PASS'

        ELSE 'FAIL'

    END AS customer_reconciliation,

    CASE

        WHEN opening_mrr_usd

            + new_mrr_usd

            - cancelled_mrr_usd

            = closing_mrr_usd

        THEN 'PASS'

        ELSE 'FAIL'

    END AS mrr_reconciliation

FROM movement;

-- Cohort retention analysis

CREATE OR REPLACE VIEW analytics.v_customer_cohorts AS

WITH cohorts AS (

    SELECT

        customer_id,

        cohort_month,

        cancelled_at,

        monthly_contract_usd

    FROM analytics.v_customer_value

),

calendar AS (

    SELECT month

    FROM analytics.v_monthly_performance

),

cohort_activity AS (

    SELECT

        c.cohort_month,

        d.month AS reporting_month,

        (

            EXTRACT(
                YEAR FROM d.month
            )

            - EXTRACT(
                YEAR FROM c.cohort_month
            )

        )::INTEGER * 12

        +

        (

            EXTRACT(
                MONTH FROM d.month
            )

            - EXTRACT(
                MONTH FROM c.cohort_month
            )

        )::INTEGER AS cohort_age,

        COUNT(*) AS cohort_size,

        COUNT(*) FILTER (

            WHERE c.cancelled_at IS NULL

            OR c.cancelled_at >=

                d.month + INTERVAL '1 month'

        ) AS retained_customers,

        COALESCE(

            SUM(c.monthly_contract_usd) FILTER (

                WHERE c.cancelled_at IS NULL

                OR c.cancelled_at >=

                    d.month + INTERVAL '1 month'
            ),

            0

        ) AS retained_mrr_usd

    FROM cohorts c

    JOIN calendar d

        ON d.month >= c.cohort_month

    GROUP BY

        c.cohort_month,

        d.month
)

SELECT

    *,

    ROUND(

        100.0 * retained_customers

        / NULLIF(cohort_size, 0),

        2

    ) AS retention_pct,

    cohort_size - retained_customers

        AS cumulative_churned

FROM cohort_activity;

COMMIT;

