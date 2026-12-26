-- Email campaign performance

BEGIN;

CREATE OR REPLACE VIEW analytics.v_email_performance AS

WITH email_summary AS (

    SELECT

        e.email_id,

        e.campaign_id,

        e.sent_at,

        COUNT(i.lead_id) AS sent,

        COUNT(*) FILTER (
            WHERE i.delivered
        ) AS delivered,

        COUNT(*) FILTER (
            WHERE i.opened
        ) AS opened,

        COUNT(*) FILTER (
            WHERE i.clicked
        ) AS clicked

    FROM marketing.email_campaigns e

    LEFT JOIN marketing.email_interactions i

        USING (email_id)

    GROUP BY

        e.email_id,

        e.campaign_id,

        e.sent_at
)

SELECT

    *,

    sent - delivered AS undelivered,

    ROUND(

        100.0 * delivered

        / NULLIF(sent, 0),

        4

    ) AS delivery_rate_pct,

    ROUND(

        100.0 * opened

        / NULLIF(delivered, 0),

        4

    ) AS open_rate_pct,

    ROUND(

        100.0 * clicked

        / NULLIF(delivered, 0),

        4

    ) AS ctr_pct,

    ROUND(

        100.0 * clicked

        / NULLIF(opened, 0),

        4

    ) AS ctor_pct

FROM email_summary;

-- SEO keyword perofrmance

CREATE OR REPLACE VIEW analytics.v_seo_keywords AS

SELECT

    k.keyword_id,

    k.keyword,

    k.service_id,

    COUNT(p.date) AS observed_days,

    COALESCE(
        SUM(p.impressions),
        0
    ) AS impressions,

    COALESCE(
        SUM(p.clicks),
        0
    ) AS clicks,

    ROUND(

        100.0 * SUM(p.clicks)

        / NULLIF(SUM(p.impressions), 0),

        4

    ) AS ctr_pct,

    ROUND(

        AVG(p.position),

        2

    ) AS avg_position,

    ROUND(

        SUM(p.position * p.impressions)::NUMERIC

        / NULLIF(SUM(p.impressions), 0),

        2

    ) AS weighted_position,

    MIN(p.position) AS best_position,

    MAX(p.position) AS worst_position,

    COUNT(*) FILTER (

        WHERE p.position <= 3

    ) AS top_3_observations,

    COUNT(*) FILTER (

        WHERE p.position <= 10

    ) AS top_10_observations

FROM marketing.seo_keywords k

LEFT JOIN marketing.seo_daily_performance p

    USING (keyword_id)

GROUP BY

    k.keyword_id,

    k.keyword,

    k.service_id;

-- Monthly SEO trends

CREATE OR REPLACE VIEW analytics.v_seo_monthly AS

WITH monthly AS (

    SELECT

        DATE_TRUNC(
            'month',
            date
        )::DATE AS month,

        COUNT(DISTINCT keyword_id)
            AS active_keywords,

        SUM(impressions) AS impressions,

        SUM(clicks) AS clicks,

        ROUND(

            100.0 * SUM(clicks)

            / NULLIF(SUM(impressions), 0),

            4

        ) AS ctr_pct,

        ROUND(

            SUM(position * impressions)::NUMERIC

            / NULLIF(SUM(impressions), 0),

            2

        ) AS weighted_position

    FROM marketing.seo_daily_performance

    GROUP BY 1

),

history AS (

    SELECT

        *,

        LAG(clicks) OVER (

            ORDER BY month

        ) AS previous_clicks,

        LAG(impressions) OVER (

            ORDER BY month

        ) AS previous_impressions

    FROM monthly
)

SELECT

    *,

    ROUND(

        100.0 * (

            clicks - previous_clicks

        )

        / NULLIF(previous_clicks, 0),

        4

    ) AS click_growth_pct,

    ROUND(

        100.0 * (

            impressions - previous_impressions

        )

        / NULLIF(previous_impressions, 0),

        4

    ) AS impression_growth_pct

FROM history;

-- Social media performance

CREATE OR REPLACE VIEW analytics.v_social_performance AS

SELECT

    platform,

    format AS content_format,

    COUNT(*) AS posts,

    SUM(impressions) AS impressions,

    SUM(engagements) AS engagements,

    ROUND(

        AVG(impressions),

        2

    ) AS avg_impressions_per_post,

    ROUND(

        AVG(engagements),

        2

    ) AS avg_engagements_per_post,

    ROUND(

        100.0 * SUM(engagements)

        / NULLIF(SUM(impressions), 0),

        4

    ) AS engagement_rate_pct

FROM marketing.social_media_posts

GROUP BY

    platform,

    format;

-- Monthly competitor intelligence

CREATE OR REPLACE VIEW analytics.v_competitor_monthly AS

WITH monthly AS (

    SELECT

        c.competitor_id,

        c.name AS competitor,

        DATE_TRUNC(

            'month',

            m.date

        )::DATE AS month,

        COUNT(DISTINCT m.date)
            AS observed_days,

        SUM(m.estimated_visits)
            AS estimated_visits,

        AVG(m.estimated_visits)
            AS avg_daily_visits

    FROM marketing.competitors c

    JOIN marketing.competitor_metrics m

        USING (competitor_id)

    GROUP BY

        c.competitor_id,

        c.name,

        DATE_TRUNC('month', m.date)

),

history AS (

    SELECT

        *,

        LAG(avg_daily_visits) OVER (

            PARTITION BY competitor_id

            ORDER BY month

        ) AS previous_avg_daily_visits,

        AVG(avg_daily_visits) OVER (

            PARTITION BY competitor_id

            ORDER BY month

            ROWS BETWEEN

                2 PRECEDING

                AND CURRENT ROW

        ) AS rolling_3m_daily_visits

    FROM monthly
)

SELECT

    *,

    ROUND(

        100.0 * (

            avg_daily_visits

            - previous_avg_daily_visits
        )

        / NULLIF(previous_avg_daily_visits, 0),

        4

    ) AS traffic_growth_pct,

    ROUND(

        100.0 * avg_daily_visits

        / NULLIF(

            SUM(avg_daily_visits) OVER (

                PARTITION BY month

            ),

            0
        ),

        4

    ) AS tracked_traffic_share_pct,

    DENSE_RANK() OVER (

        PARTITION BY month

        ORDER BY avg_daily_visits DESC

    ) AS traffic_rank

FROM history;

COMMIT;

