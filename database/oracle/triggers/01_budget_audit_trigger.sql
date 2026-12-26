CREATE OR REPLACE TRIGGER trg_im_budget_audit

AFTER UPDATE OF allocated_budget_cents

ON im_channel_performance

FOR EACH ROW

BEGIN

    IF :OLD.allocated_budget_cents

       <> :NEW.allocated_budget_cents THEN

        INSERT INTO im_budget_audit
        (

            channel_id,

            old_budget_cents,

            new_budget_cents,

            changed_by,

            changed_at

        )

        VALUES
        (

            :NEW.channel_id,

            :OLD.allocated_budget_cents,

            :NEW.allocated_budget_cents,

            USER,

            SYSTIMESTAMP

        );

    END IF;

END;
/