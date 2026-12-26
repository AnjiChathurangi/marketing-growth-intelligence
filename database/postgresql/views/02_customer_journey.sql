BEGIN;

CREATE OR REPLACE VIEW analytics.v_customer_journey AS

WITH event_summary AS (

    SELECT

        session_id,

        MIN(event_at) FILTER (
            WHERE event_name = 'page_view'
        ) AS page_view_at,

        MIN(event_at) FILTER (
            WHERE event_name = 'view_service'
        ) AS service_at,

        MIN(event_at) FILTER (
            WHERE event_name = 'view_pricing'
        ) AS pricing_at,

        MIN(event_at) FILTER (
            WHERE event_name = 'request_demo'
        ) AS demo_at,

        MIN(event_at) FILTER (
            WHERE event_name = 'generate_lead'
        ) AS lead_event_at,

        COUNT(*) AS event_count

    FROM marketing.website_events

    GROUP BY session_id
),

journey AS (

    SELECT

        s.session_id,
        s.visitor_id,
        s.channel_id,
        m.channel,

        s.campaign_id,
        s.device,
        s.service_id,
        s.started_at,

        e.page_view_at,
        e.service_at,
        e.pricing_at,
        e.demo_at,
        e.lead_event_at,
        e.event_count,

        l.lead_id,
        l.created_at AS lead_created_at,

        o.opportunity_id,
        o.opened_at,
        o.closed_at,
        o.status AS opportunity_status,

        c.customer_id,
        c.customer_since,

        COALESCE(
            a.collected_usd,
            0
        ) AS collected_usd

    FROM marketing.website_sessions s

    JOIN marketing.marketing_channels m
        USING (channel_id)

    LEFT JOIN event_summary e
        USING (session_id)

    LEFT JOIN marketing.leads l
        USING (session_id)

    LEFT JOIN marketing.opportunities o
        USING (lead_id)

    LEFT JOIN marketing.customers c
        USING (opportunity_id)

    LEFT JOIN analytics.v_lead_outcomes a
        ON a.lead_id = l.lead_id
)

SELECT

    *,

    CASE
        WHEN service_at >= started_at
        THEN 1 ELSE 0
    END AS viewed_service,

    CASE
        WHEN pricing_at >= service_at
        THEN 1 ELSE 0
    END AS viewed_pricing,

    CASE
        WHEN service_at >= started_at
        AND demo_at >= service_at
        THEN 1 ELSE 0
    END AS requested_demo,

    CASE
        WHEN service_at >= started_at
        AND demo_at >= service_at
        AND lead_event_at >= demo_at
        AND lead_id IS NOT NULL
        THEN 1 ELSE 0
    END AS generated_lead,

    CASE
        WHEN opportunity_id IS NOT NULL
        AND opened_at >= lead_created_at
        THEN 1 ELSE 0
    END AS became_opportunity,

    CASE
        WHEN customer_id IS NOT NULL
        AND opportunity_status = 'won'
        AND customer_since >= opened_at
        THEN 1 ELSE 0
    END AS became_customer,

    ROUND(

        EXTRACT(
            EPOCH FROM (
                demo_at - started_at
            )
        ) / 60.0,

        2

    ) AS minutes_to_demo,

    ROUND(

        EXTRACT(
            EPOCH FROM (
                lead_created_at - started_at
            )
        ) / 60.0,

        2

    ) AS minutes_to_lead,

    ROUND(

        EXTRACT(
            EPOCH FROM (
                opened_at - lead_created_at
            )
        ) / 86400.0,

        2

    ) AS days_to_opportunity,

    ROUND(

        EXTRACT(
            EPOCH FROM (
                customer_since - lead_created_at
            )
        ) / 86400.0,

        2

    ) AS days_to_customer

FROM journey;

COMMIT;