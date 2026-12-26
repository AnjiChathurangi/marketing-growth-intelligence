-- ==========================================
-- 01. CHANNEL PERFORMANCE TABLE
-- ==========================================

CREATE TABLE im_channel_performance
(

    channel_id NUMBER(5)
        CONSTRAINT pk_im_channel PRIMARY KEY,

    channel_name VARCHAR2(100) NOT NULL,

    spend_cents NUMBER(18, 0) NOT NULL,

    lead_count NUMBER(12, 0) NOT NULL,

    customer_count NUMBER(12, 0) NOT NULL,

    revenue_cents NUMBER(18, 0) NOT NULL,

    allocated_budget_cents NUMBER(18, 0)
        DEFAULT 0 NOT NULL,

    last_updated TIMESTAMP
        DEFAULT SYSTIMESTAMP NOT NULL,

    CONSTRAINT uq_im_channel_name
        UNIQUE (channel_name),

    CONSTRAINT ck_im_spend
        CHECK (spend_cents >= 0),

    CONSTRAINT ck_im_leads
        CHECK (lead_count >= 0),

    CONSTRAINT ck_im_customers
        CHECK (
            customer_count >= 0
            AND customer_count <= lead_count
        ),

    CONSTRAINT ck_im_revenue
        CHECK (revenue_cents >= 0),

    CONSTRAINT ck_im_budget
        CHECK (allocated_budget_cents >= 0)

);


-- ==========================================
-- 02. BUDGET AUDIT TABLE
-- ==========================================

CREATE TABLE im_budget_audit
(

    audit_id NUMBER
        GENERATED ALWAYS AS IDENTITY,

    channel_id NUMBER(5) NOT NULL,

    old_budget_cents NUMBER(18, 0),

    new_budget_cents NUMBER(18, 0),

    changed_by VARCHAR2(128) NOT NULL,

    changed_at TIMESTAMP
        DEFAULT SYSTIMESTAMP NOT NULL,

    CONSTRAINT pk_im_audit
        PRIMARY KEY (audit_id),

    CONSTRAINT fk_im_audit_channel
        FOREIGN KEY (channel_id)

        REFERENCES im_channel_performance(
            channel_id
        )

);


-- ==========================================
-- 03. MARKETING ALERTS TABLE
-- ==========================================

CREATE TABLE im_marketing_alerts
(

    alert_id NUMBER
        GENERATED ALWAYS AS IDENTITY,

    channel_id NUMBER(5) NOT NULL,

    alert_type VARCHAR2(50) NOT NULL,

    alert_message VARCHAR2(500) NOT NULL,

    severity VARCHAR2(20) NOT NULL,

    created_at TIMESTAMP
        DEFAULT SYSTIMESTAMP NOT NULL,

    CONSTRAINT pk_im_alert
        PRIMARY KEY (alert_id),

    CONSTRAINT fk_im_alert_channel

        FOREIGN KEY (channel_id)

        REFERENCES im_channel_performance(
            channel_id
        ),

    CONSTRAINT ck_im_severity

        CHECK (

            severity IN (

                'LOW',
                'MEDIUM',
                'HIGH',
                'CRITICAL'

            )

        )

);