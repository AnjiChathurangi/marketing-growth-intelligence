"""GA4 traffic acquisition analysis tests."""

import pandas as pd
import pytest

from src.analytics.ga4_traffic_analysis import (

    load_ga4_data,
    validate_traffic_data,
    calculate_channel_kpis,
    reconcile_ga4_totals

)


@pytest.fixture(scope="module")
def ga4_data():

    return load_ga4_data()


@pytest.fixture(scope="module")
def analysis(ga4_data):

    traffic, totals = ga4_data

    return calculate_channel_kpis(
        traffic,
        totals
    ).set_index("channel")


def test_channel_count(ga4_data):

    traffic, _ = ga4_data

    assert len(traffic) == 10


def test_unique_channels(ga4_data):

    traffic, _ = ga4_data

    assert traffic["channel"].is_unique


def test_traffic_validation(ga4_data):

    traffic, _ = ga4_data

    validate_traffic_data(traffic)


def test_reported_sessions(ga4_data):

    _, totals = ga4_data

    assert totals["sessions"] == 138789


def test_total_revenue(ga4_data):

    traffic, _ = ga4_data

    assert traffic["total_revenue"].sum() == (
        pytest.approx(467839.27, abs=0.001)
    )


def test_email_revenue_per_session(analysis):

    assert analysis.loc[
        "Email",
        "revenue_per_session"
    ] == pytest.approx(6.68)


def test_paid_search_revenue(analysis):

    assert analysis.loc[
        "Paid Search",
        "revenue_per_session"
    ] == pytest.approx(0.80)


def test_direct_bounce_rate(analysis):

    assert analysis.loc[
        "Direct",
        "bounce_rate_pct"
    ] == pytest.approx(75.08)


def test_highest_engagement(analysis):

    assert (
        analysis["engagement_rate_pct"].idxmax()
        == "Organic Shopping"
    )


def test_email_efficiency(analysis):

    assert analysis.loc[
        "Email",
        "revenue_efficiency_index"
    ] > 1


def test_session_reconciliation(ga4_data):

    traffic, totals = ga4_data

    report = reconcile_ga4_totals(
        traffic,
        totals
    ).set_index("metric")

    assert report.loc[
        "sessions", "difference"
    ] == 2126

    assert report.loc[
        "sessions", "status"
    ] == "REVIEW"


def test_engaged_session_reconciliation(ga4_data):

    traffic, totals = ga4_data

    report = reconcile_ga4_totals(
        traffic,
        totals
    ).set_index("metric")

    assert report.loc[
        "engaged_sessions", "difference"
    ] == 821


def test_reconciled_metrics(ga4_data):

    traffic, totals = ga4_data

    report = reconcile_ga4_totals(
        traffic,
        totals
    ).set_index("metric")

    for metric in [

        "event_count",
        "key_events",
        "total_revenue"

    ]:

        assert report.loc[
            metric, "status"
        ] == "PASS"


def test_duplicate_channel_rejected(ga4_data):

    traffic, _ = ga4_data

    invalid = pd.concat(
        [traffic, traffic.iloc[[0]]],
        ignore_index=True
    )

    with pytest.raises(
        ValueError,
        match="Duplicate"
    ):

        validate_traffic_data(invalid)


def test_invalid_engagement_rejected(ga4_data):

    traffic, _ = ga4_data

    invalid = traffic.copy()

    invalid.loc[0, "engagement_rate_pct"] = 150

    with pytest.raises(
        ValueError,
        match="Invalid percentage"
    ):

        validate_traffic_data(invalid)


def test_negative_sessions_rejected(ga4_data):

    traffic, _ = ga4_data

    invalid = traffic.copy()

    invalid.loc[0, "sessions"] = -100

    with pytest.raises(
        ValueError,
        match="Negative"
    ):

        validate_traffic_data(invalid)