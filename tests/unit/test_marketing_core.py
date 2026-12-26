"""Unit tests for enterprise marketing core generation."""

import pandas as pd
import pytest

from config.settings import (

    DATA_START_DATE,
    DATA_END_DATE

)

from src.data_generation.marketing_core import (
    build_core
)


@pytest.fixture(scope="module")
def tables():

    return build_core()


@pytest.fixture(scope="module")
def daily(tables):

    return tables["campaign_daily_performance"]


def test_table_count(tables):

    assert len(tables) == 7


@pytest.mark.parametrize(

    "table,expected",

    [

        ("marketing_channels", 10),

        ("services", 8),

        ("sales_representatives", 25),

        ("companies", 5000),

        ("campaigns", 150),

        ("marketing_budgets", 360)

    ]

)
def test_required_record_counts(
    tables,
    table,
    expected
):

    assert len(tables[table]) == expected


@pytest.mark.parametrize(

    "table,key",

    [

        ("marketing_channels", "channel_id"),

        ("services", "service_id"),

        ("sales_representatives", "rep_id"),

        ("companies", "company_id"),

        ("campaigns", "campaign_id")

    ]

)
def test_primary_keys(
    tables,
    table,
    key
):

    assert tables[table][key].is_unique

    assert tables[table][key].notna().all()


def test_company_size(tables):

    assert tables["companies"][
        "employees"
    ].between(10, 5000).all()


def test_campaign_channel_fk(tables):

    assert tables["campaigns"][
        "channel_id"
    ].isin(

        tables["marketing_channels"][
            "channel_id"
        ]

    ).all()


def test_campaign_service_fk(tables):

    assert tables["campaigns"][
        "service_id"
    ].isin(

        tables["services"]["service_id"]

    ).all()


def test_campaign_dates(tables):

    campaigns = tables["campaigns"]

    assert (

        campaigns["start_date"]
        <= campaigns["end_date"]

    ).all()


def test_no_direct_campaigns(tables):

    assert not (

        tables["campaigns"]["channel_id"] == 10

    ).any()


def test_budget_unique_grain(tables):

    budgets = tables["marketing_budgets"]

    assert not budgets.duplicated(

        ["month", "channel_id"]

    ).any()


def test_nonnegative_budgets(tables):

    assert (

        tables["marketing_budgets"][
            "budget_cents"
        ] >= 0

    ).all()


def test_daily_unique_grain(daily):

    assert not daily.duplicated(

        ["campaign_id", "date"]

    ).any()


def test_daily_campaign_fk(tables, daily):

    assert daily["campaign_id"].isin(

        tables["campaigns"]["campaign_id"]

    ).all()


def test_nonnegative_spend(daily):

    assert (
        daily["spend_cents"] >= 0
    ).all()


def test_nonnegative_impressions(daily):

    assert (
        daily["impressions"] >= 0
    ).all()


def test_valid_clicks(daily):

    assert (
        daily["clicks"] >= 0
    ).all()

    assert (

        daily["clicks"]
        <= daily["impressions"]

    ).all()


def test_simulation_boundaries(daily):

    assert daily["date"].min() == (
        pd.Timestamp(DATA_START_DATE)
    )

    assert daily["date"].max() == (
        pd.Timestamp(DATA_END_DATE)
    )


def test_campaign_active_period(tables, daily):

    merged = daily.merge(

        tables["campaigns"][

            [
                "campaign_id",
                "start_date",
                "end_date"
            ]

        ],

        on="campaign_id",

        validate="many_to_one"

    )

    assert merged["date"].between(

        merged["start_date"],
        merged["end_date"]

    ).all()


def test_daily_channel_consistency(tables, daily):

    merged = daily.merge(

        tables["campaigns"][

            ["campaign_id", "channel_id"]

        ],

        on="campaign_id",

        suffixes=("_daily", "_master"),

        validate="many_to_one"

    )

    assert (

        merged["channel_id_daily"]
        == merged["channel_id_master"]

    ).all()


def test_monthly_channel_coverage(daily):

    coverage = daily.groupby(

        ["month", "channel_id"]

    ).size()

    assert len(coverage) == 36 * 9


def test_budget_utilization(tables, daily):

    actual = (

        daily.groupby(

            ["month", "channel_id"],

            as_index=False

        )["spend_cents"].sum()

    )

    comparison = actual.merge(

        tables["marketing_budgets"],

        on=["month", "channel_id"],

        validate="one_to_one"

    )

    utilization = (

        comparison["spend_cents"]

        / comparison["budget_cents"]

    )

    assert utilization.between(
        0.79, 1.09
    ).all()


def test_missing_values(tables):

    for frame in tables.values():

        assert not frame.isna().any().any()


def test_reproducible_generation(tables):

    regenerated = build_core()

    for name in tables:

        pd.testing.assert_frame_equal(

            tables[name],

            regenerated[name]

        )