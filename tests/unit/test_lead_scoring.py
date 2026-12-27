import numpy as np
import pandas as pd
import pytest

from sklearn.linear_model import LogisticRegression

from src.features.lead_features import (

    FEATURES,

    TARGET
)

from src.machine_learning.lead_model_training import (

    build_candidates,

    fit_model,

    get_xy,

    predict_probability,

    rank_models,

    temporal_folds
)

from src.machine_learning.lead_model_evaluation import (

    analyze_capacity,

    apply_calibration,

    capacity_metrics,

    fit_calibrator,

    probability_logits,

    probability_metrics,

    select_top_leads
)

from src.machine_learning.lead_prediction import (

    score_leads
)


@pytest.fixture
def leads():

    n = 100

    return pd.DataFrame({

        "lead_id": np.arange(n),

        "visitor_id": np.arange(n) + 1000,

        "created_at": pd.date_range(

            "2023-01-01",

            "2024-11-01",

            periods=n
        ),

        "channel": ["Email", "Google"] * 50,

        "device": ["desktop", "mobile"] * 50,

        "service": ["AI", "Cloud"] * 50,

        "industry": ["IT", "Retail"] * 50,

        "employees": np.arange(n) + 100,

        "touches_90d": [2, 3] * 50,

        "channels_90d": [1, 2] * 50,

        "clicks_90d": [0, 1] * 50,

        "pricing_views": [1, 0] * 50,

        "scrolls": [1, 1] * 50,

        TARGET: [1, 0] * 50
    })


@pytest.fixture
def bundle(leads):

    pipeline = fit_model(

        leads,

        LogisticRegression(max_iter=1000)
    )

    return {

        "pipeline": pipeline,

        "calibrator": None,

        "sales_capacity": 0.20,

        "features": FEATURES
    }


def test_candidate_count():

    assert len(build_candidates()) == 9


def test_candidate_baseline():

    assert "dummy" in build_candidates()


def test_feature_selection(leads):

    X, y = get_xy(leads)

    assert list(X.columns) == FEATURES

    assert TARGET not in X.columns

    assert len(y) == 100


def test_temporal_fold_count(leads):

    assert len(list(temporal_folds(leads))) == 3


def test_temporal_label_maturity(leads):

    for _, train, validation in temporal_folds(leads):

        last_label = (

            train["created_at"].max()

            + pd.Timedelta(days=45)
        )

        assert last_label < (

            validation["created_at"].min()
        )


def test_no_cv_overlap(leads):

    for _, train, validation in temporal_folds(leads):

        assert set(

            train["lead_id"]

        ).isdisjoint(

            validation["lead_id"]
        )


def test_pipeline_predictions(leads, bundle):

    p = predict_probability(

        bundle["pipeline"],

        leads
    )

    assert len(p) == 100

    assert np.isfinite(p).all()


def test_probability_range(leads, bundle):

    p = predict_probability(

        bundle["pipeline"],

        leads
    )

    assert ((p >= 0) & (p <= 1)).all()


def test_model_ranking():

    data = pd.DataFrame({

        "model": ["A"] * 3 + ["B"] * 3,

        "fold": [1, 2, 3, 1, 2, 3],

        "average_precision": [

            0.3, 0.4, 0.5,

            0.5, 0.6, 0.7
        ],

        "roc_auc": [

            0.6, 0.7, 0.8,

            0.7, 0.8, 0.9
        ],

        "brier_score": [

            0.2, 0.2, 0.2,

            0.1, 0.1, 0.1
        ]
    })

    result = rank_models(data)

    assert result.iloc[0]["model"] == "B"


def test_probability_logit():

    result = probability_logits([0.5])

    assert result[0, 0] == pytest.approx(0)


def test_logit_boundary_protection():

    result = probability_logits([0, 1])

    assert np.isfinite(result).all()


def test_invalid_probability():

    with pytest.raises(ValueError):

        probability_logits([1.2])


def test_missing_probability():

    with pytest.raises(ValueError):

        probability_logits([np.nan])


def test_no_calibration():

    p = np.array([0.2, 0.4, 0.7])

    result = apply_calibration(p, None)

    np.testing.assert_allclose(result, p)


def test_sigmoid_calibration():

    data = pd.DataFrame({

        "lead_id": [1, 2, 3, 4],

        "actual": [0, 0, 1, 1],

        "probability": [0.1, 0.2, 0.8, 0.9]
    })

    calibrator = fit_calibrator(data)

    p = apply_calibration(

        [0.2, 0.8],

        calibrator
    )

    assert p[1] > p[0]


def test_duplicate_calibration_leads():

    data = pd.DataFrame({

        "lead_id": [1, 1],

        "actual": [0, 1],

        "probability": [0.2, 0.8]
    })

    with pytest.raises(ValueError):

        fit_calibrator(data)


def test_perfect_prediction_metrics():

    result = probability_metrics(

        [0, 0, 1, 1],

        [0.1, 0.2, 0.8, 0.9]
    )

    assert result["roc_auc"] == 1

    assert result["average_precision"] == 1


def test_brier_score():

    result = probability_metrics(

        [0, 1],

        [0.2, 0.8]
    )

    assert result["brier_score"] == (

        pytest.approx(0.04)
    )


def test_capacity_selection():

    selected = select_top_leads(

        [0.1, 0.8, 0.7, 0.2],

        0.50
    )

    assert selected.tolist() == [

        0, 1, 1, 0
    ]


def test_capacity_count():

    selected = select_top_leads(

        np.linspace(0, 1, 100),

        0.20
    )

    assert selected.sum() == 20


def test_stable_tie_breaking():

    selected = select_top_leads(

        [0.5, 0.5, 0.5, 0.5],

        0.50
    )

    assert selected.tolist() == [

        1, 1, 0, 0
    ]


def test_invalid_capacity():

    with pytest.raises(ValueError):

        select_top_leads([0.1, 0.2], 1.5)


def test_empty_predictions():

    with pytest.raises(ValueError):

        select_top_leads([], 0.2)


def test_capacity_precision():

    result = capacity_metrics(

        [1, 1, 0, 0],

        [0.9, 0.8, 0.2, 0.1],

        0.5
    )

    assert result["precision"] == 1


def test_capacity_recall():

    result = capacity_metrics(

        [1, 1, 0, 0],

        [0.9, 0.8, 0.2, 0.1],

        0.5
    )

    assert result["recall"] == 1


def test_capacity_lift():

    result = capacity_metrics(

        [1, 1, 0, 0],

        [0.9, 0.8, 0.2, 0.1],

        0.5
    )

    assert result["lift"] == 2


def test_full_capacity_lift():

    result = capacity_metrics(

        [1, 0, 0, 1],

        [0.9, 0.3, 0.2, 0.8],

        1.0
    )

    assert result["lift"] == pytest.approx(1)


def test_capacity_scenarios():

    actual = np.array([0, 1] * 50)

    p = np.linspace(0.01, 0.99, 100)

    result = analyze_capacity(actual, p)

    assert len(result) == 10


def test_prediction_record_count(leads, bundle):

    result = score_leads(leads, bundle)

    assert len(result) == len(leads)


def test_high_priority_count(leads, bundle):

    result = score_leads(leads, bundle)

    assert result["priority"].eq("High").sum() == 20


def test_medium_priority_count(leads, bundle):

    result = score_leads(leads, bundle)

    assert result["priority"].eq("Medium").sum() == 30


def test_low_priority_count(leads, bundle):

    result = score_leads(leads, bundle)

    assert result["priority"].eq("Low").sum() == 50


def test_prediction_sorting(leads, bundle):

    result = score_leads(leads, bundle)

    assert result[

        "conversion_probability"

    ].is_monotonic_decreasing


def test_lead_score_range(leads, bundle):

    result = score_leads(leads, bundle)

    assert result["lead_score"].between(

        0, 100

    ).all()


def test_missing_prediction_feature(leads, bundle):

    with pytest.raises(ValueError):

        score_leads(

            leads.drop(columns="device"),

            bundle
        )


def test_duplicate_prediction_lead(leads, bundle):

    leads.loc[1, "lead_id"] = 0

    with pytest.raises(ValueError):

        score_leads(leads, bundle)