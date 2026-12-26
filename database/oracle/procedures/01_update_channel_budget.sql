CREATE OR REPLACE PROCEDURE sp_update_channel_budget
(
    p_channel_id IN NUMBER,
    p_budget_usd IN NUMBER
)

AS

    v_budget_cents NUMBER;

BEGIN

    -- Validate budget

    IF p_budget_usd IS NULL
       OR p_budget_usd < 0 THEN

        RAISE_APPLICATION_ERROR(

            -20001,

            'Budget must be a non-negative amount.'

        );

    END IF;

    -- Convert USD to cents

    v_budget_cents := ROUND(
        p_budget_usd * 100
    );

    -- Update marketing budget

    UPDATE im_channel_performance

    SET

        allocated_budget_cents = v_budget_cents,

        last_updated = SYSTIMESTAMP

    WHERE channel_id = p_channel_id;

    -- Validate channel existence

    IF SQL%ROWCOUNT = 0 THEN

        RAISE_APPLICATION_ERROR(

            -20002,

            'Marketing channel does not exist.'

        );

    END IF;

    DBMS_OUTPUT.PUT_LINE(

        'Budget updated for channel '
        || p_channel_id

    );

END;
/