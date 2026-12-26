-- ==========================================
-- GA4 EVENT PARAMETER DISCOVERY
-- ==========================================

SELECT

    parameter.key AS parameter_name,

    COUNT(*) AS parameter_occurrences,

    COUNTIF(
        parameter.value.string_value IS NOT NULL
    ) AS string_values,

    COUNTIF(
        parameter.value.int_value IS NOT NULL
    ) AS integer_values,

    COUNTIF(
        parameter.value.double_value IS NOT NULL
    ) AS double_values,

    COUNTIF(
        parameter.value.float_value IS NOT NULL
    ) AS float_values,

    COUNT(
        DISTINCT event_name
    ) AS associated_event_types

FROM
    `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*` AS events

CROSS JOIN
    UNNEST(events.event_params) AS parameter

WHERE
    _TABLE_SUFFIX BETWEEN '20210101' AND '20210107'

GROUP BY
    parameter.key

ORDER BY
    parameter_occurrences DESC;