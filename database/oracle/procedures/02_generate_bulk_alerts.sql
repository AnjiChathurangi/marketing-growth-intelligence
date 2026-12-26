CREATE OR REPLACE PROCEDURE sp_im_bulk_alerts
(
    p_threshold IN NUMBER DEFAULT 15
)

IS

    TYPE t_channel_ids IS TABLE OF
        im_channel_performance.channel_id%TYPE;

    TYPE t_messages IS TABLE OF
        VARCHAR2(500);

    v_ids t_channel_ids;

    v_messages t_messages;

    v_run_id NUMBER;

BEGIN

    IF p_threshold IS NULL

       OR p_threshold < 0

       OR p_threshold > 100 THEN

        RAISE_APPLICATION_ERROR(

            -20011,

            'Threshold must be between 0 and 100.'

        );

    END IF;

    SELECT seq_im_report_run.NEXTVAL

    INTO v_run_id

    FROM dual;

    SELECT

        channel_id,

        'Run ' || v_run_id

        || ' - '

        || channel_name

        || ' conversion rate is '

        || fn_im_conversion_rate(

            customer_count,

            lead_count

        )

        || '%'

    BULK COLLECT INTO

        v_ids,

        v_messages

    FROM im_channel_performance

    WHERE fn_im_conversion_rate(

        customer_count,

        lead_count

    ) < p_threshold;

    IF v_ids.COUNT > 0 THEN

        FORALL i IN 1 .. v_ids.COUNT

            INSERT INTO im_marketing_alerts
            (

                channel_id,

                alert_type,

                alert_message,

                severity

            )

            VALUES
            (

                v_ids(i),

                'LOW_CONVERSION',

                v_messages(i),

                'HIGH'

            );

    END IF;

    DBMS_OUTPUT.PUT_LINE(

        'Report run: ' || v_run_id

    );

    DBMS_OUTPUT.PUT_LINE(

        'Alerts generated: ' || v_ids.COUNT

    );

END;
/