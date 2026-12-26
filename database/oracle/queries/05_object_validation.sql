SELECT

    object_name,

    object_type,

    status

FROM user_objects

WHERE object_name IN (

    'SP_UPDATE_CHANNEL_BUDGET',

    'SP_IM_BULK_ALERTS',

    'FN_IM_CONVERSION_RATE',

    'FN_IM_COST_PER_LEAD',

    'FN_IM_REVENUE_RATIO',

    'PKG_IM_MARKETING',

    'TRG_IM_BUDGET_AUDIT',

    'VW_IM_CHANNEL_KPIS',

    'SEQ_IM_REPORT_RUN',

    'IDX_IM_AUDIT_CHANNEL',

    'IDX_IM_ALERT_CHANNEL'

)

ORDER BY

    object_type,

    object_name;