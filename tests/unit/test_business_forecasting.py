import math

import numpy as np
import pandas as pd
import pytest

from src.forecasting.business_forecasting import (

    MODELS,

    TARGETS,

    backtest_target,

    calculate_error_margin,

    calculate_forecast_metrics,

    compare_models,

    evaluate_holdout,

    forecast_future,

    generate_forecasts,

    select_models,

    summarize_quarter,

    validate_forecasts,

    validate_history
)


@pytest.fixture
def history():

    data = pd.DataFrame({

        "month": pd.date_range(

            "2023-01-01",

            periods=36,

            freq="MS"
        )
    })

    for index, target in enumerate(

        TARGETS,

        start=1
    ):

        data[target] = (

            np.arange(1, 37, dtype=float)

            * index
        )

    return data


@pytest.fixture
def backtests(history):

    return pd.concat(

        [

            backtest_target(history, target)

            for target in TARGETS
        ],

        ignore_index=True
    )


@pytest.fixture
def future(history, backtests):

    comparison = compare_models(backtests)

    selected = select_models(comparison)

    return forecast_future(

        history,

        selected,

        backtests
    )


def test_history_validation(history):

    assert validate_history(history)


def test_empty_history(history):

    with pytest.raises(ValueError):

        validate_history(history.iloc[:0])


def test_missing_month(history):

    with pytest.raises(ValueError):

        validate_history(history.iloc[:-1])


def test_duplicate_month(history):

    history.loc[1, "month"] = history.loc[0, "month"]

    with pytest.raises(ValueError):

        validate_history(history)


def test_unordered_months(history):

    with pytest.raises(ValueError):

        validate_history(history.iloc[::-1])


def test_negative_history(history):

    history.loc[0, "sessions"] = -10

    with pytest.raises(ValueError):

        validate_history(history)


def test_missing_observation(history):

    history.loc[0, "new_leads"] = np.nan

    with pytest.raises(ValueError):

        validate_history(history)


def test_missing_target(history):

    with pytest.raises(ValueError):

        validate_history(

            history.drop(columns="sessions")
        )


def test_model_count():

    result = generate_forecasts(

        np.arange(1, 25)
    )

    assert set(result) == set(MODELS)


def test_naive_forecast():

    result = generate_forecasts(

        np.arange(1, 13)
    )

    np.testing.assert_allclose(

        result["last"],

        [12, 12, 12]
    )


def test_moving_average():

    result = generate_forecasts(

        np.arange(1, 13)
    )

    np.testing.assert_allclose(

        result["mean3"],

        [11, 11, 11]
    )


def test_seasonal_forecast():

    result = generate_forecasts(

        np.arange(1, 25)
    )

    np.testing.assert_allclose(

        result["seasonal"],

        [13, 14, 15]
    )


def test_linear_trend():

    result = generate_forecasts(

        np.arange(1, 13)
    )

    np.testing.assert_allclose(

        result["trend6"],

        [13, 14, 15]
    )


def test_non_negative_trend():

    result = generate_forecasts(

        np.arange(12, 0, -1)
    )

    assert (result["trend6"] >= 0).all()


def test_short_history():

    with pytest.raises(ValueError):

        generate_forecasts([1, 2, 3])


def test_invalid_forecasting_values():

    values = np.ones(12)

    values[0] = np.inf

    with pytest.raises(ValueError):

        generate_forecasts(values)


def test_perfect_forecast():

    result = calculate_forecast_metrics(

        [10, 20, 30],

        [10, 20, 30]
    )

    assert result["mae"] == 0

    assert result["rmse"] == 0

    assert result["wape_pct"] == 0

    assert result["bias"] == 0


def test_mae():

    result = calculate_forecast_metrics(

        [10, 20, 30],

        [12, 18, 34]
    )

    assert result["mae"] == pytest.approx(

        8 / 3
    )


def test_rmse():

    result = calculate_forecast_metrics(

        [10, 20, 30],

        [12, 18, 34]
    )

    assert result["rmse"] == pytest.approx(

        math.sqrt(8)
    )


def test_wape():

    result = calculate_forecast_metrics(

        [100, 200],

        [110, 180]
    )

    assert result["wape_pct"] == pytest.approx(10)


def test_positive_bias():

    result = calculate_forecast_metrics(

        [10, 20],

        [15, 25]
    )

    assert result["bias"] == 5


def test_negative_bias():

    result = calculate_forecast_metrics(

        [20, 30],

        [15, 25]
    )

    assert result["bias"] == -5


def test_zero_wape_denominator():

    result = calculate_forecast_metrics(

        [0, 0],

        [0, 0]
    )

    assert math.isnan(result["wape_pct"])


def test_inconsistent_lengths():

    with pytest.raises(ValueError):

        calculate_forecast_metrics(

            [1, 2],

            [1]
        )


def test_backtest_record_count(history):

    result = backtest_target(

        history,

        "new_leads"
    )

    assert len(result) == 72


def test_backtest_fold_count(history):

    result = backtest_target(

        history,

        "new_leads"
    )

    assert result["fold"].nunique() == 6


def test_backtest_temporal_order(history):

    result = backtest_target(

        history,

        "sessions"
    )

    assert (

        result["training_end"]

        < result["forecast_month"]

    ).all()


def test_holdout_excluded_from_backtesting(backtests):

    assert backtests["forecast_month"].max() == (

        pd.Timestamp("2025-09-01")
    )


def test_total_backtesting_predictions(backtests):

    assert len(backtests) == 432


def test_model_comparison_count(backtests):

    result = compare_models(backtests)

    assert len(result) == 24


def test_best_model_for_linear_data(backtests):

    result = compare_models(backtests)

    winners = select_models(result)

    assert set(winners.values()) == {"trend6"}


def test_holdout_record_count(history, backtests):

    selected = select_models(

        compare_models(backtests)
    )

    metrics, predictions = evaluate_holdout(

        history,

        selected
    )

    assert len(metrics) == 6

    assert len(predictions) == 18


def test_error_margin(backtests):

    result = calculate_error_margin(

        backtests,

        "sessions",

        "last",

        1
    )

    assert result == pytest.approx(1)


def test_future_forecast_count(future):

    assert len(future) == 18


def test_future_months(future):

    assert future["forecast_month"].min() == (

        pd.Timestamp("2026-01-01")
    )

    assert future["forecast_month"].max() == (

        pd.Timestamp("2026-03-01")
    )


def test_forecast_validation(future):

    assert validate_forecasts(future)


def test_invalid_lower_scenario(future):

    future.loc[0, "lower_scenario"] = 99999999

    with pytest.raises(ValueError):

        validate_forecasts(future)


def test_quarterly_totals(future):

    result = summarize_quarter(future)

    sessions = result.loc[

        result["target"] == "sessions"

    ].iloc[0]

    assert sessions["base_forecast"] == (

        pytest.approx(37 + 38 + 39)
    )


def test_quarter_end_mrr(future):

    result = summarize_quarter(future)

    mrr = result.loc[

        result["target"] == "mrr_usd"

    ].iloc[0]

    expected = future.loc[

        future["target"] == "mrr_usd",

        "base_forecast"

    ].iloc[-1]

    assert mrr["base_forecast"] == (

        pytest.approx(expected)
    )