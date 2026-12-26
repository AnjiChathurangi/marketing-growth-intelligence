BEGIN;

CREATE OR REPLACE VIEW analytics.v_experiment_metrics AS

WITH experiment_summary AS (

    SELECT

        e.experiment_id,

        e.name AS experiment_name,

        COUNT(a.visitor_id) AS total_assignments,

        COUNT(DISTINCT a.visitor_id)
            AS unique_visitors,

        COUNT(*) FILTER (

            WHERE a.variant = 'A'

        ) AS control_visitors,

        COUNT(*) FILTER (

            WHERE a.variant = 'B'

        ) AS treatment_visitors,

        COUNT(*) FILTER (

            WHERE a.variant = 'A'

            AND a.demo_clicked

        ) AS control_clicks,

        COUNT(*) FILTER (

            WHERE a.variant = 'B'

            AND a.demo_clicked

        ) AS treatment_clicks,

        COUNT(*) FILTER (

            WHERE a.variant NOT IN ('A', 'B')

        ) AS invalid_variants

    FROM marketing.experiments e

    LEFT JOIN marketing.experiment_assignments a

        USING (experiment_id)

    GROUP BY

        e.experiment_id,

        e.name
)

SELECT

    *,

    ROUND(

        100.0 * control_clicks

        / NULLIF(control_visitors, 0),

        4

    ) AS control_conversion_pct,

    ROUND(

        100.0 * treatment_clicks

        / NULLIF(treatment_visitors, 0),

        4

    ) AS treatment_conversion_pct,

    ROUND(

        100.0 * (

            treatment_clicks::NUMERIC

            / NULLIF(treatment_visitors, 0)

            -

            control_clicks::NUMERIC

            / NULLIF(control_visitors, 0)
        ),

        4

    ) AS absolute_uplift_pp,

    CASE

        WHEN total_assignments = unique_visitors

        AND control_visitors = 2500

        AND treatment_visitors = 2500

        AND invalid_variants = 0

        THEN 'PASS'

        ELSE 'REVIEW'

    END AS assignment_validation

FROM experiment_summary;

COMMIT;