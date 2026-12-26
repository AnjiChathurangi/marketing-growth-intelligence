DECLARE

    v_total NUMBER := 0;

    v_value NUMBER;

    v_result VARCHAR2(100);

    PROCEDURE check_true
    (
        p_condition BOOLEAN,

        p_test_name VARCHAR2
    )

    IS

    BEGIN

        IF p_condition THEN

            v_total := v_total + 1;

            DBMS_OUTPUT.PUT_LINE(

                'PASS - ' || p_test_name

            );

        ELSE

            RAISE_APPLICATION_ERROR(

                -20100,

                'FAILED - ' || p_test_name

            );

        END IF;

    END check_true;

BEGIN

    SAVEPOINT validation_start;

    -- 01. Channel count

    SELECT COUNT(*)
    INTO v_value
    FROM im_channel_performance;

    check_true(

        v_value = 10,

        'Channel count'

    );

    -- 02. Lead reconciliation

    SELECT SUM(lead_count)
    INTO v_value
    FROM im_channel_performance;

    check_true(

        v_value = 15000,

        'Lead reconciliation'

    );

    -- 03. Customer reconciliation

    SELECT SUM(customer_count)
    INTO v_value
    FROM im_channel_performance;

    check_true(

        v_value = 2500,

        'Customer reconciliation'

    );

    -- 04. Revenue reconciliation

    SELECT SUM(revenue_cents)
    INTO v_value
    FROM im_channel_performance;

    check_true(

        v_value = 1568550100,

        'Revenue reconciliation'

    );

    -- 05. Marketing expenditure

    SELECT SUM(spend_cents)
    INTO v_value
    FROM im_channel_performance;

    check_true(

        v_value = 72703995,

        'Spend reconciliation'

    );

    -- 06. Conversion calculation

    check_true(

        fn_im_conversion_rate(

            2500, 15000

        ) = 16.67,

        'Conversion calculation'

    );

    -- 07. Zero denominator

    check_true(

        fn_im_conversion_rate(

            0, 0

        ) IS NULL,

        'Zero denominator handling'

    );

    -- 08. Cost per lead

    check_true(

        fn_im_cost_per_lead(

            100000, 100

        ) = 10,

        'Cost per lead calculation'

    );

    -- 09. Revenue ratio

    check_true(

        fn_im_revenue_ratio(

            500000, 100000

        ) = 5,

        'Revenue ratio'

    );

    -- 10. High performance

    check_true(

        pkg_im_marketing.classify_channel(25)

        = 'HIGH PERFORMANCE',

        'High performance classification'

    );

    -- 11. Good performance

    check_true(

        pkg_im_marketing.classify_channel(17)

        = 'GOOD',

        'Good classification'

    );

    -- 12. Low performance

    check_true(

        pkg_im_marketing.classify_channel(10)

        = 'NEEDS REVIEW',

        'Low performance classification'

    );

    -- 13. Dynamic SQL

    check_true(

        pkg_im_marketing.get_metric(

            7, 'CUSTOMERS'

        ) = 520,

        'Dynamic SQL retrieval'

    );

    -- 14. Analytical view

    SELECT COUNT(*)

    INTO v_value

    FROM vw_im_channel_kpis;

    check_true(

        v_value = 10,

        'Analytical view'

    );

    -- 15. Negative budget rejection

    BEGIN

        sp_update_channel_budget(

            1, -500

        );

        check_true(

            FALSE,

            'Negative budget rejection'

        );

    EXCEPTION

        WHEN OTHERS THEN

            check_true(

                SQLCODE = -20001,

                'Negative budget rejection'

            );

    END;

    -- 16. Invalid channel rejection

    BEGIN

        sp_update_channel_budget(

            9999, 1000

        );

        check_true(

            FALSE,

            'Invalid channel rejection'

        );

    EXCEPTION

        WHEN OTHERS THEN

            check_true(

                SQLCODE = -20002,

                'Invalid channel rejection'

            );

    END;

    -- 17. Unsupported metric rejection

    BEGIN

        v_value := pkg_im_marketing.get_metric(

            1, 'INVALID_METRIC'

        );

        check_true(

            FALSE,

            'Unsupported metric rejection'

        );

    EXCEPTION

        WHEN OTHERS THEN

            check_true(

                SQLCODE = -20007,

                'Unsupported metric rejection'

            );

    END;

    -- 18. Invalid experiment threshold

    BEGIN

        sp_im_bulk_alerts(150);

        check_true(

            FALSE,

            'Invalid threshold rejection'

        );

    EXCEPTION

        WHEN OTHERS THEN

            check_true(

                SQLCODE = -20011,

                'Invalid threshold rejection'

            );

    END;

    ROLLBACK TO validation_start;

    DBMS_OUTPUT.PUT_LINE(

        '===================================='

    );

    DBMS_OUTPUT.PUT_LINE(

        'TOTAL TESTS PASSED: ' || v_total

    );

    DBMS_OUTPUT.PUT_LINE(

        'ORACLE VALIDATION COMPLETED'

    );

EXCEPTION

    WHEN OTHERS THEN

        ROLLBACK TO validation_start;

        RAISE;

END;
/