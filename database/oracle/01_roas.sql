-- Run as a script in Oracle FreeSQL. Enable DBMS Output if needed.
-- Local function inside an anonymous block. Creates no permanent objects.
DECLARE
    FUNCTION roas(revenue NUMBER, spend NUMBER) RETURN NUMBER IS
    BEGIN
        IF spend < 0 THEN
            RAISE_APPLICATION_ERROR(-20001, 'Spend must be nonnegative');
        END IF;
        RETURN ROUND(revenue / NULLIF(spend, 0), 2);
    END;
BEGIN
    DBMS_OUTPUT.PUT_LINE('Google Ads = ' || roas(3600, 1200));
    DBMS_OUTPUT.PUT_LINE('LinkedIn Ads = ' || roas(5400, 1200));
    IF roas(100, 0) IS NOT NULL THEN
        RAISE_APPLICATION_ERROR(-20002, 'Zero spend check failed');
    END IF;
END;
/
