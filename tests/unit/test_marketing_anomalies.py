import numpy as np
import pandas as pd
import pytest

from src.machine_learning.marketing_anomalies import (

    MONITORING_FEATURES,

    calculate_iqr_limits,

    detect_anomalies,

    detect_budget_violations,

    detect_statistical_flags,

    prepare_monitoring_features,

    train_anomaly_detector
)


@pytest.fixture
def history():

    return pd.DataFrame({

        "month": pd.date_range(

            "2023-01-01",

            periods=36,

            freq="MS"
        ),

        "sessions": np.arange(4000, 4036),

        "new_leads": np.arange(400, 436),

        "spend_usd": np.arange(20000, 20036),

        "invoiced_usd": np.full(36, 100000),

        "unpaid_usd": np.full(36, 4000)
    })


@pytest.fixture
def budgets():

    return pd.DataFrame({

        "month": pd.to_datetime([

            "2025-01-01",

            "2025-02-01",

            "2025-03-01"
        ]),

        "channel_id": [1, 1, 1],

        "channel": ["Google"] * 3,

        "budget_usd": [1000, 1000, 1000],

        "spend_usd": [900, 1100, 1300]
    })


def test_monitoring_features(history):

    data = prepare_monitoring_features(history)

    assert set(MONITORING_FEATURES).issubset(

        data.columns
    )


def test_lead_rate(history):

    data = prepare_monitoring_features(history)

    assert data.iloc[0]["lead_rate_pct"] == 10


def test_unpaid_percentage(history):

    data = prepare_monitoring_features(history)

    assert data.iloc[0]["unpaid_pct"] == 4


def test_duplicate_month(history):

    history.loc[1, "month"] = history.loc[0, "month"]

    with pytest.raises(ValueError):

        prepare_monitoring_features(history)


def test_zero_sessions(history):

    history.loc[0, "sessions"] = 0

    with pytest.raises(ValueError):

        prepare_monitoring_features(history)


def test_zero_invoices(history):

    history.loc[0, "invoiced_usd"] = 0

    with pytest.raises(ValueError):

        prepare_monitoring_features(history)


def test_negative_values(history):

    history.loc[0, "spend_usd"] = -100

    with pytest.raises(ValueError):

        prepare_monitoring_features(history)


def test_iqr_limits(history):

    data = prepare_monitoring_features(history)

    limits = calculate_iqr_limits(data)

    assert len(limits) == 5

    assert (

        limits["upper_limit"]

        >= limits["lower_limit"]

    ).all()


def test_statistical_outlier(history):

    data = prepare_monitoring_features(history)

    limits = calculate_iqr_limits(data.iloc[:24])

    monitoring = data.iloc[24:].copy()

    monitoring.loc[24, "sessions"] = 100000

    flags = detect_statistical_flags(

        monitoring,

        limits
    )

    assert bool(flags.loc[24, "sessions"])


def test_isolation_forest(history):

    data = prepare_monitoring_features(history)

    model = train_anomaly_detector(data.iloc[:24])

    predictions = model.predict(

        data[MONITORING_FEATURES]
    )

    assert set(predictions).issubset({-1, 1})


def test_monitoring_period(history):

    monitoring, _, _ = detect_anomalies(history)

    assert len(monitoring) == 12

    assert monitoring["month"].min() == (

        pd.Timestamp("2025-01-01")
    )


def test_risk_scores(history):

    monitoring, _, _ = detect_anomalies(history)

    assert np.isfinite(

        monitoring["risk_score"]

    ).all()


def test_short_monitoring_history(history):

    with pytest.raises(ValueError):

        detect_anomalies(history.iloc[:24])


def test_budget_violation_count(budgets):

    result = detect_budget_violations(budgets)

    assert len(result) == 2


def test_excess_spending(budgets):

    result = detect_budget_violations(budgets)

    assert result["excess_spend_usd"].sum() == 400


def test_high_severity_budget(budgets):

    result = detect_budget_violations(budgets)

    assert result["severity"].eq("High").sum() == 1


def test_negative_budget(budgets):

    budgets.loc[0, "budget_usd"] = -1

    with pytest.raises(ValueError):

        detect_budget_violations(budgets)