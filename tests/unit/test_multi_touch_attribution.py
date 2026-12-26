import pandas as pd
import pytest

from src.attribution.multi_touch_attribution import (

    MODELS,

    allocate_cents,

    analyze_path_lengths,

    calculate_attribution,

    calculate_weights,

    compare_models,

    reconcile_attribution,

    validate_paths
)


@pytest.fixture
def paths():

    return pd.DataFrame({

        "customer_id": [1, 1, 1, 2],

        "touch_id": [101, 102, 103, 104],

        "channel": [

            "Google Ads",

            "LinkedIn Ads",

            "Email",

            "Direct"
        ],

        "collected_cents": [

            10000,

            10000,

            10000,

            20000
        ],

        "days_before_lead": [

            30, 10, 1, 5
        ],

        "touch_position": [

            1, 2, 3, 1
        ],

        "touch_count": [

            3, 3, 3, 1
        ],

        "touch_at": pd.to_datetime([

            "2025-01-01",

            "2025-01-21",

            "2025-01-30",

            "2025-01-26"
        ]),

        "lead_created_at": pd.to_datetime([

            "2025-01-31"

        ] * 4)
    })


def test_valid_paths(paths):

    assert validate_paths(paths)


def test_empty_paths(paths):

    with pytest.raises(ValueError):

        validate_paths(paths.iloc[:0])


def test_duplicate_touch(paths):

    paths.loc[1, "touch_id"] = 101

    with pytest.raises(ValueError):

        validate_paths(paths)


def test_future_touchpoint(paths):

    paths.loc[0, "days_before_lead"] = -1

    with pytest.raises(ValueError):

        validate_paths(paths)


def test_lookback_limit(paths):

    paths.loc[0, "days_before_lead"] = 366

    with pytest.raises(ValueError):

        validate_paths(paths)


def test_inconsistent_revenue(paths):

    paths.loc[1, "collected_cents"] = 500

    with pytest.raises(ValueError):

        validate_paths(paths)


def test_invalid_order(paths):

    paths.loc[0, "touch_position"] = 3

    with pytest.raises(ValueError):

        validate_paths(paths)


def test_first_touch():

    weights = calculate_weights([30, 10, 1])

    assert weights["first_touch"] == [

        1, 0, 0
    ]


def test_last_touch():

    weights = calculate_weights([30, 10, 1])

    assert weights["last_touch"] == [

        0, 0, 1
    ]


def test_linear_weights():

    weights = calculate_weights([30, 10, 1])

    assert weights["linear"] == pytest.approx([

        1 / 3,

        1 / 3,

        1 / 3
    ])


def test_position_based_weights():

    weights = calculate_weights([30, 10, 1])

    assert weights["position_based"] == (

        pytest.approx([0.4, 0.2, 0.4])
    )


def test_two_touch_position_based():

    weights = calculate_weights([30, 1])

    assert weights["position_based"] == [

        0.5, 0.5
    ]


def test_single_touch():

    weights = calculate_weights([5])

    for model in MODELS:

        assert weights[model] == [1.0]


def test_time_decay_order():

    weights = calculate_weights([90, 60, 30])

    decay = weights["time_decay"]

    assert decay[0] < decay[1] < decay[2]


def test_time_decay_half_life():

    weights = calculate_weights([60, 30])

    decay = weights["time_decay"]

    assert decay[1] == pytest.approx(

        decay[0] * 2
    )


def test_all_weights_sum_to_one():

    weights = calculate_weights([90, 60, 30, 1])

    for model in MODELS:

        assert sum(weights[model]) == (

            pytest.approx(1.0)
        )


def test_invalid_half_life():

    with pytest.raises(ValueError):

        calculate_weights(

            [30, 10],

            half_life=0
        )


def test_empty_touchpoints():

    with pytest.raises(ValueError):

        calculate_weights([])


def test_financial_rounding():

    result = allocate_cents(

        10000,

        [1 / 3, 1 / 3, 1 / 3]
    )

    assert result == [

        3334, 3333, 3333
    ]

    assert sum(result) == 10000


def test_zero_collections():

    result = allocate_cents(

        0,

        [0.4, 0.2, 0.4]
    )

    assert result == [0, 0, 0]


def test_negative_collections():

    with pytest.raises(ValueError):

        allocate_cents(

            -100,

            [0.5, 0.5]
        )


def test_invalid_weight_total():

    with pytest.raises(ValueError):

        allocate_cents(

            10000,

            [0.3, 0.3]
        )


def test_attribution_record_count(paths):

    result = calculate_attribution(paths)

    assert len(result) == 20


def test_attribution_models(paths):

    result = calculate_attribution(paths)

    assert set(result["model"]) == set(MODELS)


def test_financial_reconciliation(paths):

    attribution = calculate_attribution(paths)

    result = reconcile_attribution(

        paths,

        attribution
    )

    assert len(result) == 5

    assert (result["status"] == "PASS").all()

    assert (result["attributed_usd"] == 300).all()


def test_detect_corrupted_allocation(paths):

    attribution = calculate_attribution(paths)

    attribution.loc[0, "attributed_cents"] += 1

    with pytest.raises(ValueError):

        reconcile_attribution(

            paths,

            attribution
        )


def test_channel_comparison(paths):

    attribution = calculate_attribution(paths)

    result = compare_models(attribution)

    assert len(result) == 4

    assert result["first_touch"].sum() == 300

    assert result["last_touch"].sum() == 300


def test_path_length_summary(paths):

    result = analyze_path_lengths(paths)

    assert result["customers"].sum() == 2

    assert result["collected_usd"].sum() == 300