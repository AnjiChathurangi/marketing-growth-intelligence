"""Unit tests for customer funnel analytics."""

import pandas as pd
import pytest

from src.analytics.funnel_analysis import (

    load_funnel_data,
    validate_funnel,
    calculate_funnel_metrics,
    calculate_funnel_summary,
    calculate_device_metrics,
    simulate_conversion_improvement

)


@pytest.fixture(scope="module")
def data():

    return load_funnel_data()


@pytest.fixture(scope="module")
def metrics(data):

    funnel, _ = data

    return calculate_funnel_metrics(funnel)


@pytest.fixture(scope="module")
def summary(data):

    funnel, _ = data

    return calculate_funnel_summary(funnel)


def test_funnel_stage_count(data):

    funnel, _ = data

    assert len(funnel) == 6


def test_valid_funnel(data):

    funnel, _ = data

    validate_funnel(funnel)


def test_initial_users(summary):

    assert summary["initial_users"] == 20853


def test_converted_users(summary):

    assert summary["converted_users"] == 1813


def test_total_losses(summary):

    assert summary["lost_users"] == 19040


def test_overall_conversion(summary):

    assert summary["overall_conversion_pct"] == (
        pytest.approx(8.69)
    )


def test_overall_abandonment(summary):

    assert summary["overall_abandonment_pct"] == (
        pytest.approx(91.31)
    )


def test_largest_bottleneck(summary):

    assert (
        summary["largest_bottleneck"]
        == "View Product"
    )


def test_product_abandonment(metrics):

    assert metrics.iloc[0]["abandoned_users"] == 14508


def test_cart_abandonment(metrics):

    assert metrics.iloc[1]["abandoned_users"] == 2892


def test_final_stage(metrics):

    assert pd.isna(
        metrics.iloc[-1]["conversion_rate_pct"]
    )


def test_loss_reconciliation(metrics, summary):

    assert (
        metrics["abandoned_users"].sum()
        == summary["lost_users"]
    )


def test_percentage_reconciliation(metrics):

    valid = metrics.dropna(
        subset=["conversion_rate_pct"]
    )

    total = (

        valid["conversion_rate_pct"]
        + valid["abandonment_rate_pct"]

    )

    assert (
        (total - 100).abs() < 0.02
    ).all()


def test_mobile_conversion(data):

    _, devices = data

    result = calculate_device_metrics(
        devices
    ).set_index("device")

    assert result.loc[
        "mobile", "conversion_rate_pct"
    ] == pytest.approx(20.25)


def test_desktop_conversion(data):

    _, devices = data

    result = calculate_device_metrics(
        devices
    ).set_index("device")

    assert result.loc[
        "desktop", "conversion_rate_pct"
    ] == pytest.approx(35.05)


def test_mobile_growth_scenario():

    result = simulate_conversion_improvement(
        6310, 1278, 25
    )

    assert result[
        "incremental_conversions"
    ] == pytest.approx(299.5)


def test_product_growth_scenario():

    result = simulate_conversion_improvement(
        20853, 6345, 35
    )

    assert result[
        "incremental_conversions"
    ] == pytest.approx(953.55)


def test_invalid_target():

    with pytest.raises(ValueError):

        simulate_conversion_improvement(
            1000, 200, 120
        )


def test_increasing_funnel_rejected(data):

    funnel, _ = data

    invalid = funnel.copy()

    invalid.loc[1, "active_users"] = 30000

    with pytest.raises(
        ValueError,
        match="cannot increase"
    ):

        validate_funnel(invalid)


def test_negative_users_rejected(data):

    funnel, _ = data

    invalid = funnel.copy()

    invalid.loc[2, "active_users"] = -100

    with pytest.raises(
        ValueError,
        match="Negative"
    ):

        validate_funnel(invalid)


def test_zero_initial_users(data):

    funnel, _ = data

    invalid = funnel.copy()

    invalid["active_users"] = 0

    with pytest.raises(
        ValueError,
        match="cannot be zero"
    ):

        validate_funnel(invalid)