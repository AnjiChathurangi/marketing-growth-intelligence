DECLARE

    v_total_leads NUMBER;

    v_total_customers NUMBER;

    v_total_revenue NUMBER;

    v_conversion_rate NUMBER;

BEGIN

    SELECT

        SUM(lead_count),

        SUM(customer_count),

        SUM(revenue_cents) / 100

    INTO

        v_total_leads,

        v_total_customers,

        v_total_revenue

    FROM im_channel_performance;

    v_conversion_rate := ROUND(

        v_total_customers

        / NULLIF(v_total_leads, 0)

        * 100,

        2

    );

    DBMS_OUTPUT.PUT_LINE(
        'IM CLOUD TECHNOLOGIES'
    );

    DBMS_OUTPUT.PUT_LINE(
        '-----------------------------'
    );

    DBMS_OUTPUT.PUT_LINE(
        'Total leads: ' || v_total_leads
    );

    DBMS_OUTPUT.PUT_LINE(
        'Total customers: ' || v_total_customers
    );

    DBMS_OUTPUT.PUT_LINE(
        'Revenue USD: ' || v_total_revenue
    );

    DBMS_OUTPUT.PUT_LINE(
        'Conversion rate: ' || v_conversion_rate || '%'
    );

    IF v_conversion_rate >= 20 THEN

        DBMS_OUTPUT.PUT_LINE(
            'Performance: EXCELLENT'
        );

    ELSIF v_conversion_rate >= 15 THEN

        DBMS_OUTPUT.PUT_LINE(
            'Performance: GOOD'
        );

    ELSE

        DBMS_OUTPUT.PUT_LINE(
            'Performance: NEEDS REVIEW'
        );

    END IF;

EXCEPTION

    WHEN OTHERS THEN

        DBMS_OUTPUT.PUT_LINE(
            'Error: ' || SQLERRM
        );

        RAISE;

END;
/