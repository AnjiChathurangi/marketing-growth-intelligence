import pandas as pd
import pytest

from src.analytics.exploratory_analysis import (

    analyze_channels,

    analyze_devices,

    analyze_monthly_changes,

    analyze_seasonality,

    calculate_correlations,

    calculate_descriptive_statistics,

    detect_iqr_outliers
)


@pytest.fixture
def channels():

    return pd.DataFrame({

        "channel": ["Email", "Google", "Direct"],

        "spend_usd": [100, 300, 0],

        "collected_usd": [600, 300, 100],

        "customers": [10, 5, 2]
    })


@pytest.fixture
def monthly():

    return pd.DataFrame({

        "month": pd.date_range(
            "2023-01-01",
            periods=12,
            freq="MS"
        ),

        "spend_usd": range(100, 1300, 100),

        "new_leads": range(10, 130, 10),

        "new_customers": range(1, 13),

        "invoiced_usd": range(1000, 13000, 1000),

        "collected_usd": range(900, 11700, 900),

        "unpaid_usd": range(100, 1300, 100),

        "active_end": range(5, 65, 5),

        "mrr_usd": range(500, 6500, 500)
    })


def test_spend_share(channels):

    result = analyze_channels(channels)

    assert result["spend_share_pct"].sum() == (
        pytest.approx(100)
    )


def test_collection_share(channels):

    result = analyze_channels(channels)

    assert result["collection_share_pct"].sum() == (
        pytest.approx(100)
    )


def test_allocation_gap(channels):

    result = analyze_channels(channels)

    email = result.loc[
        result["channel"] == "Email"
    ].iloc[0]

    assert email["allocation_gap_pp"] == 35


def test_allocation_gap_reconciliation(channels):

    result = analyze_channels(channels)

    assert result["allocation_gap_pp"].sum() == (
        pytest.approx(0, abs=0.001)
    )


def test_zero_spend_classification(channels):

    result = analyze_channels(channels)

    direct = result.loc[
        result["channel"] == "Direct"
    ].iloc[0]

    assert direct["review_category"] == (
        "No recorded spend"
    )


def test_zero_customer_protection(channels):

    channels.loc[0, "customers"] = 0

    result = analyze_channels(channels)

    email = result.loc[
        result["channel"] == "Email"
    ].iloc[0]

    assert pd.isna(
        email["spend_per_customer_usd"]
    )


def test_invalid_spend(channels):

    channels["spend_usd"] = 0

    with pytest.raises(ValueError):

        analyze_channels(channels)


def test_detect_outlier():

    values = pd.Series(
        [10, 11, 12, 13, 14, 15, 500]
    )

    result = detect_iqr_outliers(values)

    assert result.sum() == 1

    assert bool(result.iloc[-1])


def test_no_outliers():

    values = pd.Series(
        [10, 11, 12, 13, 14]
    )

    result = detect_iqr_outliers(values)

    assert result.sum() == 0


def test_missing_value_not_outlier():

    values = pd.Series(
        [10, 11, None, 13, 14]
    )

    result = detect_iqr_outliers(values)

    assert not bool(result.iloc[2])


def test_descriptive_statistics(monthly):

    result = calculate_descriptive_statistics(
        monthly
    )

    assert len(result) == 8

    assert "skewness" in result.columns

    assert "median" in result.columns


def test_correlation_shape(monthly):

    result = calculate_correlations(monthly)

    assert result.shape == (8, 8)


def test_positive_correlation(monthly):

    result = calculate_correlations(monthly)

    assert result.loc[
        "spend_usd",
        "new_leads"
    ] == pytest.approx(1)


def test_monthly_difference(monthly):

    result = analyze_monthly_changes(monthly)

    assert pd.isna(
        result.iloc[0]["new_leads_change"]
    )

    assert result.iloc[1][
        "new_leads_change"
    ] == 10


def test_seasonality_months(monthly):

    result = analyze_seasonality(monthly)

    assert len(result) == 12


def test_seasonality_index(monthly):

    result = analyze_seasonality(monthly)

    assert result[
        "lead_seasonality_index"
    ].mean() == pytest.approx(
        100,
        abs=0.01
    )


def test_seasonality_ranking(monthly):

    result = analyze_seasonality(monthly)

    best = result.loc[
        result["lead_rank"] == 1
    ].iloc[0]

    assert best["month_name"] == "December"


def test_device_conversion():

    leads = pd.DataFrame({

        "lead_id": [1, 2, 3, 4],

        "device": [
            "desktop",
            "desktop",
            "mobile",
            "mobile"
        ],

        "opportunity_id": [
            1, 2, 3, None
        ],

        "customer_id": [
            1, 2, None, None
        ],

        "collected_usd": [
            100, 200, 0, 0
        ]
    })

    result = analyze_devices(leads)

    desktop = result.loc[
        result["device"] == "desktop"
    ].iloc[0]

    assert desktop["conversion_pct"] == 100

    assert desktop["customers"] == 2

    assert desktop["collected_usd"] == 300


def test_device_lead_reconciliation():

    leads = pd.DataFrame({

        "lead_id": [1, 2, 3],

        "device": [
            "desktop",
            "mobile",
            "tablet"
        ],

        "opportunity_id": [1, None, None],

        "customer_id": [1, None, None],

        "collected_usd": [500, 0, 0]
    })

    result = analyze_devices(leads)

    assert result["leads"].sum() == 3

    assert result["lead_share_pct"].sum() == (
        pytest.approx(100, abs=0.02)
    )