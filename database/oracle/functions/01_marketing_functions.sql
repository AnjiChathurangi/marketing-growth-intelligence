CREATE OR REPLACE FUNCTION fn_im_conversion_rate
(
    p_customers IN NUMBER,
    p_leads IN NUMBER
)

RETURN NUMBER

DETERMINISTIC

IS

BEGIN

    IF p_leads IS NULL OR p_leads = 0 THEN

        RETURN NULL;

    END IF;

    IF p_leads < 0
       OR p_customers < 0
       OR p_customers > p_leads THEN

        RAISE_APPLICATION_ERROR(

            -20003,

            'Invalid customer or lead count.'

        );

    END IF;

    RETURN ROUND(

        p_customers / p_leads * 100,

        2

    );

END;
/

CREATE OR REPLACE FUNCTION fn_im_cost_per_lead
(
    p_spend_cents IN NUMBER,
    p_leads IN NUMBER
)

RETURN NUMBER

DETERMINISTIC

IS

BEGIN

    IF p_spend_cents < 0
       OR p_leads < 0 THEN

        RAISE_APPLICATION_ERROR(

            -20004,

            'Negative expenditure or leads.'

        );

    END IF;

    RETURN ROUND(

        p_spend_cents

        / NULLIF(p_leads, 0)

        / 100,

        2

    );

END;
/


CREATE OR REPLACE FUNCTION fn_im_revenue_ratio
(
    p_revenue_cents IN NUMBER,
    p_spend_cents IN NUMBER
)

RETURN NUMBER

DETERMINISTIC

IS

BEGIN

    IF p_revenue_cents < 0
       OR p_spend_cents < 0 THEN

        RAISE_APPLICATION_ERROR(

            -20005,

            'Negative revenue or expenditure.'

        );

    END IF;

    RETURN ROUND(

        p_revenue_cents

        / NULLIF(p_spend_cents, 0),

        2

    );

END;
/

