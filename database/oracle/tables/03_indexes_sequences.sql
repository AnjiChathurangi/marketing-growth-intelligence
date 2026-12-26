CREATE INDEX idx_im_audit_channel

ON im_budget_audit(

    channel_id,

    changed_at

);


CREATE INDEX idx_im_alert_channel

ON im_marketing_alerts(

    channel_id,

    severity

);


CREATE SEQUENCE seq_im_report_run

START WITH 1

INCREMENT BY 1

NOCYCLE

CACHE 20;