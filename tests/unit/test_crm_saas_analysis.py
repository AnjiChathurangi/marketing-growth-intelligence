import math

import pandas as pd
import pytest

from src.analytics.crm_saas_analysis import (

    analyze_payment_failures,

    build_retention_matrix,

    calculate_channel_economics,

    calculate_weighted_retention,

    estimate_clv,

    segment_customers,

    simulate_payment_recovery,

    summarize_segments,

    validate_datasets
)


@pytest.fixture
def customers():

    return pd.DataFrame({

        "customer_id": [1, 2, 3, 4],

        "subscription_id": [10, 20, 30, 40],

        "channel_id": [1, 1, 2, 2],

        "channel": [

            "Google",

            "Google",

            "Email",

            "Email"
        ],

        "invoices": [10, 10, 10, 10],

        "failed_invoices": [0, 1, 0, 2],

        "invoiced_usd": [

            1000, 2000, 3000, 4000
        ],

        "collected_usd": [

            1000, 1800, 3000, 3200
        ],

        "unpaid_usd": [

            0, 200, 0, 800
        ],

        "monthly_contract_usd": [

            100, 200, 300, 400
        ]
    })


@pytest.fixture
def monthly():

    return pd.DataFrame({

        "month": pd.date_range(

            "2025-01-01",

            periods=2,

            freq="MS"
        ),

        "opening_customers": [0, 2],

        "closing_customers": [2, 4],

        "opening_mrr_usd": [0, 300],

        "closing_mrr_usd": [300, 1000],

        "customer_reconciliation": [

            "PASS", "PASS"
        ],

        "mrr_reconciliation": [

            "PASS", "PASS"
        ]
    })


@pytest.fixture
def channels():

    return pd.DataFrame({

        "channel_id": [1, 2],

        "channel": ["Google", "Email"],

        "spend_usd": [500, 100]
    })


@pytest.fixture
def cohorts():

    return pd.DataFrame({

        "cohort_month": pd.to_datetime([

            "2025-01-01",

            "2025-01-01",

            "2025-02-01"
        ]),

        "cohort_age": [0, 1, 0],

        "cohort_size": [100, 100, 50],

        "retained_customers": [100, 80, 50],

        "retention_pct": [100, 80, 100]
    })


def test_valid_financial_data(customers, monthly):

    assert validate_datasets(customers, monthly)


def test_duplicate_customer(customers, monthly):

    customers.loc[1, "customer_id"] = 1

    with pytest.raises(ValueError):

        validate_datasets(customers, monthly)


def test_duplicate_subscription(customers, monthly):

    customers.loc[1, "subscription_id"] = 10

    with pytest.raises(ValueError):

        validate_datasets(customers, monthly)


def test_financial_mismatch(customers, monthly):

    customers.loc[0, "collected_usd"] = 500

    with pytest.raises(ValueError):

        validate_datasets(customers, monthly)


def test_customer_reconciliation(customers, monthly):

    monthly.loc[0, "customer_reconciliation"] = "FAIL"

    with pytest.raises(ValueError):

        validate_datasets(customers, monthly)


def test_mrr_reconciliation(customers, monthly):

    monthly.loc[0, "mrr_reconciliation"] = "FAIL"

    with pytest.raises(ValueError):

        validate_datasets(customers, monthly)


def test_customer_continuity(customers, monthly):

    monthly.loc[1, "opening_customers"] = 100

    with pytest.raises(ValueError):

        validate_datasets(customers, monthly)


def test_mrr_continuity(customers, monthly):

    monthly.loc[1, "opening_mrr_usd"] = 999

    with pytest.raises(ValueError):

        validate_datasets(customers, monthly)


def test_clv_calculation():

    result = estimate_clv(

        arpa=100,

        monthly_churn=0.05,

        gross_margin=0.75
    )

    assert result == pytest.approx(1500)


def test_zero_churn():

    result = estimate_clv(

        arpa=100,

        monthly_churn=0
    )

    assert math.isnan(result)


def test_invalid_margin():

    with pytest.raises(ValueError):

        estimate_clv(100, 0.05, 1.5)


def test_negative_churn():

    with pytest.raises(ValueError):

        estimate_clv(100, -0.05)


def test_negative_arpa():

    with pytest.raises(ValueError):

        estimate_clv(-100, 0.05)


def test_marketing_cac(customers, channels):

    result = calculate_channel_economics(

        customers,

        channels
    )

    google = result.loc[

        result["channel"] == "Google"

    ].iloc[0]

    assert google["marketing_cac_usd"] == 250


def test_channel_collections(customers, channels):

    result = calculate_channel_economics(

        customers,

        channels
    )

    assert result[

        "total_collections_usd"

    ].sum() == 9000


def test_zero_spend_protection(customers, channels):

    channels.loc[0, "spend_usd"] = 0

    result = calculate_channel_economics(

        customers,

        channels
    )

    google = result.loc[

        result["channel"] == "Google"

    ].iloc[0]

    assert pd.isna(

        google["observed_value_to_cac"]
    )


def test_payment_reconciliation(customers):

    result = analyze_payment_failures(customers)

    assert result["unpaid_usd"].sum() == 1000

    assert result["failed_invoices"].sum() == 3


def test_payment_failure_rate(customers):

    result = analyze_payment_failures(customers)

    google = result.loc[

        result["channel"] == "Google"

    ].iloc[0]

    assert google["invoice_failure_pct"] == 5


def test_payment_recovery():

    result = simulate_payment_recovery(

        1000,

        recovery_rates=(0.25,)
    )

    assert result.iloc[0][

        "potential_recovery_usd"

    ] == 250


def test_recovery_reconciliation():

    result = simulate_payment_recovery(1000)

    assert (

        result["potential_recovery_usd"]

        + result["remaining_unpaid_usd"]

        == 1000

    ).all()


def test_invalid_recovery_rate():

    with pytest.raises(ValueError):

        simulate_payment_recovery(

            1000,

            recovery_rates=(1.1,)
        )


def test_negative_unpaid_amount():

    with pytest.raises(ValueError):

        simulate_payment_recovery(-100)


def test_customer_segmentation(customers):

    result = segment_customers(customers)

    assert len(result) == 4

    assert result["value_segment"].notna().all()


def test_payment_risk(customers):

    result = segment_customers(customers)

    assert (

        result["payment_risk"] == "Payment review"

    ).sum() == 2


def test_segment_reconciliation(customers):

    segmented = segment_customers(customers)

    result = summarize_segments(segmented)

    assert result["customers"].sum() == 4

    assert result["collected_usd"].sum() == 9000


def test_retention_matrix(cohorts):

    result = build_retention_matrix(cohorts)

    assert result.shape == (2, 2)

    assert result.loc["2025-01", "M1"] == 80


def test_unobserved_cohort_period(cohorts):

    result = build_retention_matrix(cohorts)

    assert pd.isna(

        result.loc["2025-02", "M1"]
    )


def test_invalid_retention(cohorts):

    cohorts.loc[0, "retention_pct"] = 120

    with pytest.raises(ValueError):

        build_retention_matrix(cohorts)


def test_weighted_retention(cohorts):

    result = calculate_weighted_retention(cohorts)

    assert result.iloc[0][

        "weighted_retention_pct"

    ] == 100

    assert result.iloc[1][

        "weighted_retention_pct"

    ] == 80


def test_duplicate_cohort_period(cohorts):

    duplicated = pd.concat(

        [cohorts, cohorts.iloc[[0]]],

        ignore_index=True
    )

    with pytest.raises(ValueError):

        build_retention_matrix(duplicated)