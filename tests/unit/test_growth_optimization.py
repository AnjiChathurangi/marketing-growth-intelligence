import numpy as np
import pandas as pd
import pytest

from src.optimization.budget_optimization import (

    compare_budget_scenarios,

    optimize_budget,

    prepare_budget_data
)

from src.analytics.quarterly_growth_plan import (

    TARGET_GROWTH,

    build_experiment_roadmap,

    build_growth_targets
)


@pytest.fixture
def budget_data():

    return pd.DataFrame({

        "channel": [

            "Email",

            "Google",

            "Direct"
        ],

        "baseline_usd": [

            1000.0,

            1000.0,

            0.0
        ],

        "leads_per_usd": [

            0.10,

            0.05,

            0.0
        ],

        "customers_per_usd": [

            0.02,

            0.01,

            0.0
        ]
    })


@pytest.fixture
def forecasts():

    return pd.DataFrame({

        "target": list(TARGET_GROWTH),

        "base_forecast": [

            1000, 100, 50,

            20, 10000, 5000
        ],

        "upper_scenario": [

            1200, 120, 60,

            25, 11000, 6000
        ]
    })


@pytest.fixture
def quality():

    return pd.DataFrame({

        "target": list(TARGET_GROWTH),

        "wape_pct": [

            10, 12, 5, 15, 2, 3
        ],

        "improvement_vs_naive_pct": [

            -5, 10, 12,

            -20, 30, 40
        ]
    })


def test_budget_reconciliation(budget_data):

    result = optimize_budget(budget_data)

    assert result["proposed_usd"].sum() == (

        pytest.approx(2000)
    )


def test_optimal_email_budget(budget_data):

    result = optimize_budget(budget_data)

    email = result.loc[

        result["channel"] == "Email"

    ].iloc[0]

    assert email["proposed_usd"] == 1100


def test_optimal_google_budget(budget_data):

    result = optimize_budget(budget_data)

    google = result.loc[

        result["channel"] == "Google"

    ].iloc[0]

    assert google["proposed_usd"] == 900


def test_zero_budget_preserved(budget_data):

    result = optimize_budget(budget_data)

    direct = result.loc[

        result["channel"] == "Direct"

    ].iloc[0]

    assert direct["proposed_usd"] == 0


def test_budget_limit(budget_data):

    result = optimize_budget(budget_data)

    assert (

        result["change_pct"].abs() <= 10.00001

    ).all()


def test_lead_improvement(budget_data):

    result = optimize_budget(budget_data)

    assert result[

        "estimated_lead_change"

    ].sum() == pytest.approx(5)


def test_customer_guardrail(budget_data):

    result = optimize_budget(budget_data)

    assert result[

        "estimated_customer_change"

    ].sum() >= -1e-8


def test_conflicting_customer_guardrail(budget_data):

    budget_data["customers_per_usd"] = [

        0.005, 0.03, 0
    ]

    result = optimize_budget(budget_data)

    assert result["change_usd"].abs().sum() == (

        pytest.approx(0)
    )


def test_no_adjustment(budget_data):

    result = optimize_budget(

        budget_data,

        max_change=0
    )

    assert result["change_usd"].abs().sum() == 0


def test_negative_adjustment(budget_data):

    with pytest.raises(ValueError):

        optimize_budget(

            budget_data,

            max_change=-0.1
        )


def test_excessive_adjustment(budget_data):

    with pytest.raises(ValueError):

        optimize_budget(

            budget_data,

            max_change=1.5
        )


def test_invalid_budget(budget_data):

    budget_data.loc[0, "baseline_usd"] = -100

    with pytest.raises(ValueError):

        optimize_budget(budget_data)


def test_missing_efficiency(budget_data):

    budget_data.loc[0, "leads_per_usd"] = np.nan

    with pytest.raises(ValueError):

        optimize_budget(budget_data)


def test_empty_budget(budget_data):

    with pytest.raises(ValueError):

        optimize_budget(budget_data.iloc[:0])


def test_sensitivity_scenarios(budget_data):

    result = compare_budget_scenarios(

        budget_data
    )

    assert len(result) == 5


def test_sensitivity_budget_conservation(budget_data):

    result = compare_budget_scenarios(

        budget_data
    )

    np.testing.assert_allclose(

        result["baseline_budget_usd"],

        result["proposed_budget_usd"]
    )


def test_sensitivity_non_decreasing(budget_data):

    result = compare_budget_scenarios(

        budget_data
    )

    assert result[

        "estimated_lead_change"

    ].is_monotonic_increasing


def test_growth_target_count(forecasts, quality):

    result = build_growth_targets(

        forecasts,

        quality
    )

    assert len(result) == 6


def test_session_growth_target(forecasts, quality):

    result = build_growth_targets(

        forecasts,

        quality
    )

    sessions = result.loc[

        result["target"] == "sessions"

    ].iloc[0]

    assert sessions["management_target"] == 1050


def test_revenue_growth_target(forecasts, quality):

    result = build_growth_targets(

        forecasts,

        quality
    )

    revenue = result.loc[

        result["target"] == "collected_usd"

    ].iloc[0]

    assert revenue["management_target"] == (

        pytest.approx(10300)
    )


def test_forecast_review(forecasts, quality):

    result = build_growth_targets(

        forecasts,

        quality
    )

    assert result["forecast_review"].eq(

        "Review baseline underperformance"

    ).sum() == 2


def test_stretch_target(forecasts, quality):

    forecasts.loc[0, "upper_scenario"] = 1010

    result = build_growth_targets(

        forecasts,

        quality
    )

    assert result.iloc[0]["target_feasibility"] == (

        "Above historical scenario range"
    )


def test_experiment_filter():

    experiments = pd.DataFrame({

        "experiment_name": [

            "Form",

            "FAQ",

            "Chat"
        ],

        "recommendation": [

            "Rollout candidate",

            "Rollout candidate",

            "Inconclusive"
        ],

        "additional_demo_clicks": [

            428, 372, 212
        ]
    })

    result = build_experiment_roadmap(

        experiments
    )

    assert len(result) == 2

    assert result.iloc[0]["experiment_name"] == "Form"

    assert result.iloc[0]["priority"] == 1