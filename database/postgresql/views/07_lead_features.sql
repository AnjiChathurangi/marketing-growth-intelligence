BEGIN;

CREATE OR REPLACE VIEW analytics.v_lead_features AS

WITH history AS (

    SELECT

        l.lead_id,

        COUNT(t.touch_id)
            AS touches_90d,

        COUNT(DISTINCT t.channel_id)
            AS channels_90d,

        COUNT(*) FILTER (

            WHERE t.kind = 'click_only'

        ) AS clicks_90d

    FROM marketing.leads l

    LEFT JOIN marketing.marketing_touchpoints t

        ON t.visitor_id = l.visitor_id

        AND t.touch_at >=

            l.created_at - INTERVAL '90 days'

        AND t.touch_at < l.created_at

    GROUP BY l.lead_id

),

events AS (

    SELECT

        l.lead_id,

        COUNT(*) FILTER (

            WHERE e.event_name = 'view_pricing'

        ) AS pricing_views,

        COUNT(*) FILTER (

            WHERE e.event_name = 'scroll'

        ) AS scrolls

    FROM marketing.leads l

    LEFT JOIN marketing.website_events e

        ON e.session_id = l.session_id

        AND e.event_at < l.created_at

    GROUP BY l.lead_id
)

SELECT

    l.lead_id,

    l.visitor_id,

    l.created_at,

    m.channel,

    w.device,

    s.service,

    c.industry,

    c.employees,

    h.touches_90d,

    h.channels_90d,

    h.clicks_90d,

    e.pricing_views,

    e.scrolls,

    CASE

        WHEN l.created_at + INTERVAL '45 days'

            >= TIMESTAMP '2026-01-01'

        THEN NULL

        WHEN a.customer_since > l.created_at

        AND a.customer_since <=

            l.created_at + INTERVAL '45 days'

        THEN 1

        ELSE 0

    END AS won_45d

FROM marketing.leads l

JOIN marketing.website_sessions w

    USING (session_id)

JOIN marketing.marketing_channels m

    ON m.channel_id = w.channel_id

JOIN marketing.services s

    ON s.service_id = l.service_id

JOIN marketing.companies c

    ON c.company_id = l.company_id

JOIN history h

    USING (lead_id)

JOIN events e

    USING (lead_id)

JOIN analytics.v_lead_outcomes a

    USING (lead_id);

COMMIT;