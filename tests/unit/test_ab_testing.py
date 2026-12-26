import pandas as pd
import pytest

from src.experimentation.ab_testing import (

    analyze_experiments,

    build_sample_size_plan,

    confidence_interval,

    holm_correction,

    recommend_action,

    required_sample_size,

    simulate_business_impact,

    two_proportion_z_test,

    validate_experiments
)


@pytest.fixture
def experiments():

    return pd.DataFrame({

        "experiment_id": [1, 2, 3],

        "experiment_name": [

            "Control Test",

            "Positive Test",

            "Negative Test"
        ],

        "control_visitors": [

            2500, 2500, 2500
        ],

        "treatment_visitors": [

            2500, 2500, 2500
        ],

        "control_clicks": [

            250, 250, 350
        ],

        "treatment_clicks": [

            250, 350, 250
        ],

        "total_assignments": [

            5000, 5000, 5000
        ],

        "unique_visitors": [

            5000, 5000, 5000
        ],

        "assignment_validation": [

            "PASS", "PASS", "PASS"
        ]
    })


def test_valid_experiment_data(experiments):

    assert validate_experiments(experiments)


def test_empty_experiments(experiments):

    with pytest.raises(ValueError):

        validate_experiments(

            experiments.iloc[:0]
        )


def test_duplicate_experiment(experiments):

    experiments.loc[1, "experiment_id"] = 1

    with pytest.raises(ValueError):

        validate_experiments(experiments)


def test_invalid_assignments(experiments):

    experiments.loc[0, "assignment_validation"] = "REVIEW"

    with pytest.raises(ValueError):

        validate_experiments(experiments)


def test_duplicate_visitors(experiments):

    experiments.loc[0, "unique_visitors"] = 4900

    with pytest.raises(ValueError):

        validate_experiments(experiments)


def test_invalid_click_count(experiments):

    experiments.loc[0, "control_clicks"] = 3000

    with pytest.raises(ValueError):

        validate_experiments(experiments)


def test_equal_conversion_rates():

    z, p = two_proportion_z_test(

        250, 2500,

        250, 2500
    )

    assert z == pytest.approx(0)

    assert p == pytest.approx(1)


def test_positive_uplift():

    z, p = two_proportion_z_test(

        250, 2500,

        350, 2500
    )

    assert z > 0

    assert p < 0.05


def test_negative_uplift():

    z, p = two_proportion_z_test(

        350, 2500,

        250, 2500
    )

    assert z < 0

    assert p < 0.05


def test_known_p_value():

    _, p = two_proportion_z_test(

        250, 2500,

        315, 2500
    )

    assert p == pytest.approx(

        0.003690,

        abs=0.000001
    )


def test_zero_visitors():

    with pytest.raises(ValueError):

        two_proportion_z_test(

            0, 0,

            100, 1000
        )


def test_invalid_successes():

    with pytest.raises(ValueError):

        two_proportion_z_test(

            200, 100,

            50, 100
        )


def test_zero_conversions():

    z, p = two_proportion_z_test(

        0, 100,

        0, 100
    )

    assert z == 0

    assert p == 1


def test_confidence_interval():

    lower, upper = confidence_interval(

        0.10, 2500,

        0.126, 2500
    )

    assert lower == pytest.approx(

        0.8464,

        abs=0.001
    )

    assert upper == pytest.approx(

        4.3536,

        abs=0.001
    )


def test_confidence_interval_includes_zero():

    lower, upper = confidence_interval(

        0.10, 2500,

        0.10, 2500
    )

    assert lower < 0

    assert upper > 0


def test_invalid_confidence_alpha():

    with pytest.raises(ValueError):

        confidence_interval(

            0.10, 2500,

            0.12, 2500,

            alpha=2
        )


def test_holm_calculation():

    result = holm_correction([

        0.01, 0.03, 0.04
    ])

    assert result == pytest.approx([

        0.03, 0.06, 0.06
    ])


def test_holm_original_order():

    result = holm_correction([

        0.04, 0.01, 0.03
    ])

    assert result == pytest.approx([

        0.06, 0.03, 0.06
    ])


def test_holm_upper_limit():

    result = holm_correction([

        0.8, 0.9, 1.0
    ])

    assert max(result) <= 1


def test_holm_single_experiment():

    assert holm_correction([0.04]) == [0.04]


def test_invalid_p_value():

    with pytest.raises(ValueError):

        holm_correction([0.5, 1.5])


def test_empty_p_values():

    with pytest.raises(ValueError):

        holm_correction([])


def test_sample_size():

    result = required_sample_size(

        0.10,

        0.12
    )

    assert result == 3841


def test_sample_size_smaller_effect():

    small_effect = required_sample_size(

        0.10,

        0.11
    )

    large_effect = required_sample_size(

        0.10,

        0.15
    )

    assert small_effect > large_effect


def test_sample_size_higher_power():

    standard = required_sample_size(

        0.10,

        0.12,

        power=0.80
    )

    higher = required_sample_size(

        0.10,

        0.12,

        power=0.90
    )

    assert higher > standard


def test_identical_sample_rates():

    with pytest.raises(ValueError):

        required_sample_size(

            0.10,

            0.10
        )


def test_invalid_baseline():

    with pytest.raises(ValueError):

        required_sample_size(

            -0.1,

            0.12
        )


def test_rollout_candidate():

    result = recommend_action(

        0.01,

        2.5
    )

    assert result == "Rollout candidate"


def test_retain_control():

    result = recommend_action(

        0.01,

        -2.5
    )

    assert result == "Retain control"


def test_inconclusive():

    result = recommend_action(

        0.20,

        3.0
    )

    assert result == "Inconclusive"


def test_small_business_effect():

    result = recommend_action(

        0.01,

        0.2
    )

    assert result == "Review business value"


def test_experiment_analysis(experiments):

    result = analyze_experiments(experiments)

    assert len(result) == 3

    assert result["adjusted_significant"].sum() == 2


def test_absolute_uplift(experiments):

    result = analyze_experiments(experiments)

    positive = result.loc[

        result["experiment_id"] == 2

    ].iloc[0]

    assert positive["absolute_uplift_pp"] == (

        pytest.approx(4.0)
    )


def test_relative_uplift(experiments):

    result = analyze_experiments(experiments)

    positive = result.loc[

        result["experiment_id"] == 2

    ].iloc[0]

    assert positive["relative_uplift_pct"] == (

        pytest.approx(40.0)
    )


def test_small_sample_rejection(experiments):

    experiments.loc[0, "control_clicks"] = 2

    with pytest.raises(ValueError):

        analyze_experiments(experiments)


def test_business_impact(experiments):

    result = analyze_experiments(experiments)

    impact = simulate_business_impact(

        result,

        projected_visitors=10000
    )

    positive = impact.loc[

        impact["experiment_id"] == 2

    ].iloc[0]

    assert positive["additional_demo_clicks"] == (

        pytest.approx(400)
    )


def test_invalid_projected_visitors(experiments):

    results = analyze_experiments(experiments)

    with pytest.raises(ValueError):

        simulate_business_impact(

            results,

            projected_visitors=0
        )


def test_sample_size_plan():

    plan = build_sample_size_plan()

    assert len(plan) == 5

    assert (

        plan["bonferroni_visitors_per_group"]

        >= plan["visitors_per_group"]

    ).all()