CREATE OR REPLACE PACKAGE pkg_im_marketing AS

    FUNCTION classify_channel
    (
        p_conversion_pct IN NUMBER
    )
    RETURN VARCHAR2;


    PROCEDURE print_channel_report
    (
        p_channel_id IN NUMBER
    );


    PROCEDURE update_budget
    (
        p_channel_id IN NUMBER,

        p_budget_usd IN NUMBER
    );


    FUNCTION get_metric
    (
        p_channel_id IN NUMBER,

        p_metric IN VARCHAR2
    )
    RETURN NUMBER;

END pkg_im_marketing;
/