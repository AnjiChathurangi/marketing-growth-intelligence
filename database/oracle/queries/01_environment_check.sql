-- ==========================================
-- 01. ORACLE ENVIRONMENT VERIFICATION
-- ==========================================

SELECT
    USER AS current_username,

    SYS_CONTEXT(
        'USERENV',
        'CURRENT_SCHEMA'
    ) AS current_schema,

    SYS_CONTEXT(
        'USERENV',
        'DB_NAME'
    ) AS database_name,

    SYSDATE AS server_date,

    SYSTIMESTAMP AS server_timestamp

FROM dual;


