import math

import pandas as pd
import pytest

from src.analytics.customer_journey_analysis import (

    analyze_sales_cycle,

    calculate_funnel,

    calculate_segment_performance,

    percentage,

    simulate_growth,

    validate_journey
)


@pytest.fixture
def journey():

    return pd.DataFrame({

        "session_id": [1, 2, 3, 4, 5],

        "sessions": [1, 1, 1, 1, 1],

        "device": [
            "desktop",
            "desktop",
            "mobile",
            "mobile",
            "tablet"
        ],

        "viewed_service": [1, 1, 1, 1, 1],

        "viewed_pricing": [1, 0, 1, 0, 0],

        "requested_demo": [1, 1, 1, 1, 0],

        "generated_lead": [1, 1, 1, 0, 0],

        "became_opportunity": [1, 1, 0, 0, 0],

        "became_customer": [1, 0, 0, 0, 0],

        "collected_usd": [1000, 0, 0, 0, 0],

        "minutes_to_demo": [1, 1, 1, 1, None],

        "minutes_to_lead": [2, 2, 2, None, None],

        "days_to_opportunity": [
            3, 5, None, None, None
        ],

        "days_to_customer": [
            10, None, None, None, None
        ]
    })


def test_valid_journey(journey):

    assert validate_journey(journey)


def test_empty_journey(journey):

    with pytest.raises(ValueError):

        validate_journey(journey.iloc[:0])


def test_duplicate_sessions(journey):

    journey.loc[1, "session_id"] = 1

    with pytest.raises(ValueError):

        validate_journey(journey)


def test_invalid_binary_flag(journey):

    journey.loc[0, "generated_lead"] = 2

    with pytest.raises(ValueError):

        validate_journey(journey)


def test_invalid_sequence(journey):

    journey.loc[0, "requested_demo"] = 0

    with pytest.raises(ValueError):

        validate_journey(journey)


def test_optional_pricing(journey):

    journey.loc[0, "viewed_pricing"] = 0

    assert validate_journey(journey)


def test_negative_collection(journey):

    journey.loc[0, "collected_usd"] = -100

    with pytest.raises(ValueError):

        validate_journey(journey)


def test_negative_duration(journey):

    journey.loc[0, "days_to_customer"] = -1

    with pytest.raises(ValueError):

        validate_journey(journey)


def test_percentage():

    assert percentage(25, 100) == 25


def test_zero_denominator():

    assert math.isnan(
        percentage(5, 0)
    )


def test_funnel_stage_count(journey):

    result = calculate_funnel(journey)

    assert len(result) == 6


def test_funnel_volumes(journey):

    result = calculate_funnel(journey)

    assert result["stage_count"].tolist() == [

        5, 5, 4, 3, 2, 1
    ]


def test_funnel_conversion(journey):

    result = calculate_funnel(journey)

    assert result.iloc[2][
        "conversion_pct"
    ] == 75


def test_funnel_abandonment(journey):

    result = calculate_funnel(journey)

    assert result.iloc[2][
        "abandonment_pct"
    ] == 25


def test_overall_retention(journey):

    result = calculate_funnel(journey)

    assert result.iloc[-1][
        "retention_from_start_pct"
    ] == 20


def test_last_stage_conversion(journey):

    result = calculate_funnel(journey)

    assert pd.isna(

        result.iloc[-1]["conversion_pct"]
    )


def test_segment_reconciliation(journey):

    result = calculate_segment_performance(

        journey,

        "device"
    )

    assert result["sessions"].sum() == 5

    assert result["leads"].sum() == 3

    assert result["customers"].sum() == 1

    assert result["collected_usd"].sum() == 1000


def test_desktop_conversion(journey):

    result = calculate_segment_performance(

        journey,

        "device"
    )

    desktop = result.loc[

        result["device"] == "desktop"

    ].iloc[0]

    assert desktop["lead_to_customer_pct"] == 50


def test_sales_cycle_duration(journey):

    result = analyze_sales_cycle(journey)

    row = result.loc[

        result["metric"] == "days_to_customer"

    ].iloc[0]

    assert row["average"] == 10

    assert row["observations"] == 1


def test_growth_scenario_count(journey):

    result = simulate_growth(journey)

    assert len(result) == 3


def test_zero_improvement(journey):

    result = simulate_growth(

        journey,

        improvements=(0,)
    )

    assert result.iloc[0][

        "additional_customers"

    ] == 0


def test_growth_rate_cap(journey):

    result = simulate_growth(

        journey,

        improvements=(1.0,)
    )

    assert result.iloc[0][

        "target_qualification_pct"

    ] == 100


def test_negative_improvement(journey):

    with pytest.raises(ValueError):

        simulate_growth(

            journey,

            improvements=(-0.05,)
        )


def test_no_opportunities(journey):

    journey["became_opportunity"] = 0

    with pytest.raises(ValueError):

        simulate_growth(journey)