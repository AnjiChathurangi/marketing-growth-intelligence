"""Integration tests for BigQuery CSV exports."""

import numpy as np
import pandas as pd
import pytest

from src.validation.bigquery_validation import (

    load_bigquery_reports,
    validate_bigquery_reports,
    EXPECTED_EVENTS,
    EXPECTED_REVENUE,
    EXPECTED_PURCHASES

)


@pytest.fixture(scope="module")
def reports():

    return load_bigquery_reports()


@pytest.fixture(scope="module")
def validation(reports):

    return validate_bigquery_reports(reports)


def test_report_count(reports):

    assert len(reports) == 6


def test_daily_records(reports):

    assert len(reports["daily"]) == 92


def test_monthly_records(reports):

    assert len(reports["monthly"]) == 3


def test_date_uniqueness(reports):

    assert reports["daily"][
        "activity_date"
    ].is_unique


@pytest.mark.parametrize(
    "name",
    ["daily", "monthly", "device", "acquisition"]
)
def test_event_reconciliation(reports, name):

    assert reports[name][
        "total_events"
    ].sum() == EXPECTED_EVENTS


@pytest.mark.parametrize(
    "name",
    ["daily", "monthly", "device", "acquisition"]
)
def test_revenue_reconciliation(reports, name):

    assert reports[name][
        "revenue_usd"
    ].sum() == pytest.approx(
        EXPECTED_REVENUE,
        abs=0.01,
        rel=0
    )


@pytest.mark.parametrize(
    "name",
    ["daily", "monthly", "device", "acquisition"]
)
def test_purchase_reconciliation(reports, name):

    assert reports[name][
        "purchase_events"
    ].sum() == EXPECTED_PURCHASES


def test_device_conversion_rates(reports):

    rates = reports["device"][
        "user_conversion_pct"
    ].dropna()

    assert rates.between(0, 100).all()


def test_product_records(reports):

    assert len(reports["product"]) > 0


def test_funnel_order(reports):

    assert reports["funnel"][
        "step"
    ].tolist() == [1, 2, 3, 4]


def test_funnel_progression(reports):

    assert reports["funnel"][
        "sessions"
    ].is_monotonic_decreasing


def test_funnel_final_stage(reports):

    assert pd.isna(

        reports["funnel"].iloc[-1][
            "next_stage_sessions"
        ]

    )


def test_funnel_stage_alignment(reports):

    funnel = reports["funnel"]

    actual = funnel[
        "next_stage_sessions"
    ].iloc[:-1]

    expected = funnel[
        "sessions"
    ].iloc[1:]

    assert np.array_equal(
        actual.to_numpy(),
        expected.to_numpy()
    )


def test_funnel_percentages(reports):

    funnel = reports["funnel"].dropna(

        subset=[
            "conversion_rate_pct",
            "abandonment_rate_pct"
        ]

    )

    total = (

        funnel["conversion_rate_pct"]
        + funnel["abandonment_rate_pct"]

    )

    assert np.allclose(
        total,
        100,
        atol=0.02,
        rtol=0
    )


def test_validation_check_count(validation):

    assert len(validation) == 24


def test_all_reconciliations_pass(validation):

    assert (
        validation["status"] == "PASS"
    ).all()