DECLARE

    v_original_budget NUMBER;

    v_new_budget NUMBER;

    v_restored_budget NUMBER;

    v_original_audits NUMBER;

    v_current_audits NUMBER;

BEGIN

    SELECT allocated_budget_cents

    INTO v_original_budget

    FROM im_channel_performance

    WHERE channel_id = 1;

    SELECT COUNT(*)

    INTO v_original_audits

    FROM im_budget_audit;

    SAVEPOINT budget_demo;

    BEGIN

        pkg_im_marketing.update_budget(

            1,

            v_original_budget / 100 + 5000

        );

        SELECT allocated_budget_cents

        INTO v_new_budget

        FROM im_channel_performance

        WHERE channel_id = 1;

        SELECT COUNT(*)

        INTO v_current_audits

        FROM im_budget_audit;

        IF v_new_budget <> v_original_budget + 500000 THEN

            RAISE_APPLICATION_ERROR(

                -20008,

                'Budget update validation failed.'

            );

        END IF;

        IF v_current_audits <> v_original_audits + 1 THEN

            RAISE_APPLICATION_ERROR(

                -20009,

                'Audit trigger validation failed.'

            );

        END IF;

        DBMS_OUTPUT.PUT_LINE(

            'Budget update: PASS'

        );

        DBMS_OUTPUT.PUT_LINE(

            'Audit trigger: PASS'

        );

    EXCEPTION

        WHEN OTHERS THEN

            ROLLBACK TO budget_demo;

            RAISE;

    END;

    ROLLBACK TO budget_demo;

    SELECT allocated_budget_cents

    INTO v_restored_budget

    FROM im_channel_performance

    WHERE channel_id = 1;

    SELECT COUNT(*)

    INTO v_current_audits

    FROM im_budget_audit;

    IF v_restored_budget <> v_original_budget

       OR v_current_audits <> v_original_audits THEN

        RAISE_APPLICATION_ERROR(

            -20010,

            'Rollback validation failed.'

        );

    END IF;

    DBMS_OUTPUT.PUT_LINE(

        'Budget rollback: PASS'

    );

    DBMS_OUTPUT.PUT_LINE(

        'Audit rollback: PASS'

    );

END;
/