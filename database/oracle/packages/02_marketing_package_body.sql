CREATE OR REPLACE PACKAGE BODY pkg_im_marketing AS

    -- ======================================
    -- 01. Channel classification
    -- ======================================

    FUNCTION classify_channel
    (
        p_conversion_pct IN NUMBER
    )
    RETURN VARCHAR2

    IS

    BEGIN

        IF p_conversion_pct IS NULL THEN

            RETURN 'UNDEFINED';

        ELSIF p_conversion_pct >= 20 THEN

            RETURN 'HIGH PERFORMANCE';

        ELSIF p_conversion_pct >= 15 THEN

            RETURN 'GOOD';

        ELSE

            RETURN 'NEEDS REVIEW';

        END IF;

    END classify_channel;


    -- ======================================
    -- 02. Channel performance report
    -- ======================================

    PROCEDURE print_channel_report
    (
        p_channel_id IN NUMBER
    )

    IS

        v_record im_channel_performance%ROWTYPE;

        v_conversion NUMBER;

    BEGIN

        SELECT *

        INTO v_record

        FROM im_channel_performance

        WHERE channel_id = p_channel_id;

        v_conversion := fn_im_conversion_rate(

            v_record.customer_count,

            v_record.lead_count

        );

        DBMS_OUTPUT.PUT_LINE(

            'Channel: ' || v_record.channel_name

        );

        DBMS_OUTPUT.PUT_LINE(

            'Leads: ' || v_record.lead_count

        );

        DBMS_OUTPUT.PUT_LINE(

            'Customers: ' || v_record.customer_count

        );

        DBMS_OUTPUT.PUT_LINE(

            'Conversion: ' || v_conversion || '%'

        );

        DBMS_OUTPUT.PUT_LINE(

            'Revenue USD: '

            || (v_record.revenue_cents / 100)

        );

        DBMS_OUTPUT.PUT_LINE(

            'Classification: '

            || classify_channel(v_conversion)

        );

    EXCEPTION

        WHEN NO_DATA_FOUND THEN

            RAISE_APPLICATION_ERROR(

                -20006,

                'Requested channel was not found.'

            );

    END print_channel_report;


    -- ======================================
    -- 03. Budget management
    -- ======================================

    PROCEDURE update_budget
    (
        p_channel_id IN NUMBER,

        p_budget_usd IN NUMBER
    )

    IS

    BEGIN

        sp_update_channel_budget(

            p_channel_id,

            p_budget_usd

        );

    END update_budget;


    -- ======================================
    -- 04. Dynamic metric retrieval
    -- ======================================

    FUNCTION get_metric
    (
        p_channel_id IN NUMBER,

        p_metric IN VARCHAR2
    )
    RETURN NUMBER

    IS

        v_column VARCHAR2(40);

        v_sql VARCHAR2(500);

        v_result NUMBER;

    BEGIN

        CASE UPPER(TRIM(p_metric))

            WHEN 'REVENUE' THEN

                v_column := 'revenue_cents';

            WHEN 'SPEND' THEN

                v_column := 'spend_cents';

            WHEN 'LEADS' THEN

                v_column := 'lead_count';

            WHEN 'CUSTOMERS' THEN

                v_column := 'customer_count';

            ELSE

                RAISE_APPLICATION_ERROR(

                    -20007,

                    'Unsupported marketing metric.'

                );

        END CASE;

        v_sql :=

            'SELECT ' || v_column ||

            ' FROM im_channel_performance ' ||

            ' WHERE channel_id = :id';

        EXECUTE IMMEDIATE v_sql

            INTO v_result

            USING p_channel_id;

        RETURN v_result;

    END get_metric;

END pkg_im_marketing;
/