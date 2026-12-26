-- ==========================================
-- 01. TEXT FUNCTIONS
-- ==========================================

SELECT

    UPPER('marketing analytics') AS uppercase_text,

    LOWER('GOOGLE ADS') AS lowercase_text,

    INITCAP('cloud migration') AS formatted_text,

    LENGTH('LinkedIn') AS text_length,

    TRIM('  Email  ') AS cleaned_text,

    'IM Cloud' || ' Technologies' AS company_name

FROM dual;


-- ==========================================
-- 02. NULL HANDLING
-- ==========================================

SELECT

    NVL(NULL, 'Unknown') AS default_value,

    NVL2(
        100,
        'Available',
        'Missing'
    ) AS availability,

    COALESCE(
        NULL,
        NULL,
        'Marketing'
    ) AS first_available,

    NULLIF(
        0,
        0
    ) AS safe_denominator

FROM dual;


-- ==========================================
-- 03. DATE FUNCTIONS
-- ==========================================

SELECT

    SYSDATE AS current_date_time,

    ADD_MONTHS(
        DATE '2025-01-01',
        3
    ) AS next_quarter,

    LAST_DAY(
        DATE '2025-02-01'
    ) AS month_end,

    TRUNC(
        SYSDATE,
        'MM'
    ) AS month_start,

    MONTHS_BETWEEN(

        DATE '2025-12-01',

        DATE '2025-01-01'

    ) AS month_difference

FROM dual;


-- ==========================================
-- 04. NUMERIC FUNCTIONS
-- ==========================================

SELECT

    ROUND(
        15685501 / 2500,
        2
    ) AS collected_per_customer,

    CEIL(
        125.25
    ) AS ceiling_value,

    FLOOR(
        125.75
    ) AS floor_value,

    MOD(
        100,
        3
    ) AS remainder_value

FROM dual;