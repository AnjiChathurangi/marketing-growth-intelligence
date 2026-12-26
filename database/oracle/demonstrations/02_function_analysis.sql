SELECT

    channel_name,

    fn_im_conversion_rate(

        customer_count,
        lead_count

    ) AS conversion_pct,

    fn_im_cost_per_lead(

        spend_cents,
        lead_count

    ) AS cost_per_lead_usd,

    fn_im_revenue_ratio(

        revenue_cents,
        spend_cents

    ) AS revenue_to_spend_ratio

FROM im_channel_performance

ORDER BY conversion_pct DESC;

