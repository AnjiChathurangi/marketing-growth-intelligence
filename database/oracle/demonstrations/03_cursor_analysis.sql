DECLARE

    CURSOR c_channels IS

        SELECT

            channel_id,

            channel_name,

            lead_count,

            customer_count,

            fn_im_conversion_rate(

                customer_count,

                lead_count

            ) AS conversion_pct

        FROM im_channel_performance

        ORDER BY conversion_pct DESC;

    v_total NUMBER := 0;

    v_review NUMBER := 0;

    v_high NUMBER := 0;

    v_status VARCHAR2(30);

BEGIN

    FOR rec IN c_channels LOOP

        v_total := v_total + 1;

        v_status :=

            pkg_im_marketing.classify_channel(

                rec.conversion_pct

            );

        IF v_status = 'NEEDS REVIEW' THEN

            v_review := v_review + 1;

        ELSIF v_status = 'HIGH PERFORMANCE' THEN

            v_high := v_high + 1;

        END IF;

        DBMS_OUTPUT.PUT_LINE(

            RPAD(rec.channel_name, 20)

            || RPAD(rec.conversion_pct || '%', 12)

            || v_status

        );

    END LOOP;

    DBMS_OUTPUT.PUT_LINE(

        '---------------------------------------'

    );

    DBMS_OUTPUT.PUT_LINE(

        'Total channels: ' || v_total

    );

    DBMS_OUTPUT.PUT_LINE(

        'High performance: ' || v_high

    );

    DBMS_OUTPUT.PUT_LINE(

        'Needs review: ' || v_review

    );

END;
/