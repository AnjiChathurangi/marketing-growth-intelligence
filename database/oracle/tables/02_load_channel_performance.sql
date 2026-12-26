-- ==========================================
-- ENTERPRISE CHANNEL PERFORMANCE LOAD
-- ==========================================

MERGE INTO im_channel_performance target

USING (

    SELECT
        1 AS channel_id,
        'Google Ads' AS channel_name,
        19198613 AS spend_cents,
        3233 AS lead_count,
        489 AS customer_count,
        313094800 AS revenue_cents
    FROM dual

    UNION ALL

    SELECT
        2, 'LinkedIn Ads',
        17149603, 1176, 250, 166194100
    FROM dual

    UNION ALL

    SELECT
        3, 'Facebook Ads',
        6844973, 1001, 144, 108756500
    FROM dual

    UNION ALL

    SELECT
        4, 'Instagram Ads',
        4490035, 650, 106, 75205400
    FROM dual

    UNION ALL

    SELECT
        5, 'YouTube',
        5676956, 602, 84, 50862400
    FROM dual

    UNION ALL

    SELECT
        6, 'Organic Search',
        8521727, 1983, 283, 169638900
    FROM dual

    UNION ALL

    SELECT
        7, 'Email',
        3016913, 2377, 520, 296382200
    FROM dual

    UNION ALL

    SELECT
        8, 'Referral',
        3516379, 545, 83, 45340600
    FROM dual

    UNION ALL

    SELECT
        9, 'Webinars',
        4288796, 469, 100, 60972500
    FROM dual

    UNION ALL

    SELECT
        10, 'Direct',
        0, 2964, 441, 282102700
    FROM dual

) source_data

ON (

    target.channel_id = source_data.channel_id

)

WHEN MATCHED THEN

    UPDATE SET

        target.channel_name =
            source_data.channel_name,

        target.spend_cents =
            source_data.spend_cents,

        target.lead_count =
            source_data.lead_count,

        target.customer_count =
            source_data.customer_count,

        target.revenue_cents =
            source_data.revenue_cents,

        target.last_updated =
            SYSTIMESTAMP

WHEN NOT MATCHED THEN

    INSERT (

        channel_id,

        channel_name,

        spend_cents,

        lead_count,

        customer_count,

        revenue_cents,

        allocated_budget_cents

    )

    VALUES (

        source_data.channel_id,

        source_data.channel_name,

        source_data.spend_cents,

        source_data.lead_count,

        source_data.customer_count,

        source_data.revenue_cents,

        ROUND(source_data.spend_cents * 1.10)

    );

COMMIT;