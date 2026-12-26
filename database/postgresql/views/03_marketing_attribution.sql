BEGIN;

CREATE OR REPLACE VIEW analytics.v_attribution_paths AS

WITH converted AS (

    SELECT

        lead_id,

        visitor_id,

        customer_id,

        created_at AS lead_created_at,

        customer_since,

        ROUND(
            collected_usd * 100
        )::BIGINT AS collected_cents

    FROM analytics.v_lead_outcomes

    WHERE customer_id IS NOT NULL

),

eligible_touches AS (

    SELECT

        c.customer_id,

        c.lead_id,

        c.visitor_id,

        c.lead_created_at,

        c.customer_since,

        c.collected_cents,

        t.touch_id,

        t.session_id,

        t.campaign_id,

        t.channel_id,

        m.channel,

        t.touch_at,

        t.kind,

        EXTRACT(

            EPOCH FROM (

                c.lead_created_at
                - t.touch_at

            )

        ) / 86400.0 AS days_before_lead

    FROM converted c

    LEFT JOIN marketing.marketing_touchpoints t

        ON t.visitor_id = c.visitor_id

        AND t.touch_at < c.lead_created_at

        AND t.touch_at >=
            c.lead_created_at - INTERVAL '365 days'

    LEFT JOIN marketing.marketing_channels m

        ON m.channel_id = t.channel_id
)

SELECT

    *,

    ROW_NUMBER() OVER (

        PARTITION BY customer_id

        ORDER BY
            touch_at,
            touch_id

    ) AS touch_position,

    COUNT(touch_id) OVER (

        PARTITION BY customer_id

    ) AS touch_count

FROM eligible_touches;

COMMIT;