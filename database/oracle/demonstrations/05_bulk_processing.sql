DECLARE

    v_before NUMBER;

    v_after NUMBER;

    v_restored NUMBER;

BEGIN

    SELECT COUNT(*)

    INTO v_before

    FROM im_marketing_alerts;

    SAVEPOINT bulk_demo;

    BEGIN

        sp_im_bulk_alerts(15);

        SELECT COUNT(*)

        INTO v_after

        FROM im_marketing_alerts;

        IF v_after - v_before <> 4 THEN

            RAISE_APPLICATION_ERROR(

                -20012,

                'Unexpected alert count.'

            );

        END IF;

        DBMS_OUTPUT.PUT_LINE(

            'Bulk processing: PASS'

        );

    EXCEPTION

        WHEN OTHERS THEN

            ROLLBACK TO bulk_demo;

            RAISE;

    END;

    ROLLBACK TO bulk_demo;

    SELECT COUNT(*)

    INTO v_restored

    FROM im_marketing_alerts;

    IF v_restored <> v_before THEN

        RAISE_APPLICATION_ERROR(

            -20013,

            'Alert rollback failed.'

        );

    END IF;

    DBMS_OUTPUT.PUT_LINE(

        'Alert rollback: PASS'

    );

END;
/