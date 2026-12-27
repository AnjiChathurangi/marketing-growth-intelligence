# Imports and configuration

from pathlib import Path

import json

import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from matplotlib.ticker import StrMethodFormatter

from src.database.load_postgres import connect


PROJECT_ROOT = Path(__file__).resolve().parents[2]


REPORT_DIR = (

    PROJECT_ROOT

    / "reports"

    / "forecasting"
)


CHART_DIR = REPORT_DIR / "charts"


MODEL_DIR = (

    PROJECT_ROOT

    / "models"

    / "forecasting"
)


HORIZON = 3

SEASONAL_PERIOD = 12

INITIAL_TRAINING_MONTHS = 15

EXPECTED_MONTHS = 36


TARGETS = [

    "sessions",

    "new_leads",

    "opportunities",

    "new_customers",

    "collected_usd",

    "mrr_usd"
]


MODELS = [

    "last",

    "mean3",

    "seasonal",

    "trend6"
]


LABELS = {

    "sessions": "Website Sessions",

    "new_leads": "New Leads",

    "opportunities": "Sales Opportunities",

    "new_customers": "New Customers",

    "collected_usd": "Collected Revenue",

    "mrr_usd": "Monthly Recurring Revenue"
}


CURRENCY_TARGETS = {

    "collected_usd",

    "mrr_usd"
}

# Load historical data

def load_history():

    query = """

        SELECT *

        FROM analytics.v_forecasting_monthly

        ORDER BY month
    """

    with connect() as connection:

        with connection.cursor() as cursor:

            cursor.execute(query)

            columns = [

                column.name

                for column in cursor.description
            ]

            data = pd.DataFrame.from_records(

                cursor.fetchall(),

                columns=columns,

                coerce_float=True
            )

    data["month"] = pd.to_datetime(

        data["month"]
    )

    return data

# Validate the historical time series

def validate_history(data):

    if data.empty:

        raise ValueError(

            "Forecasting history is empty."
        )

    required = ["month"] + TARGETS

    missing = set(required).difference(

        data.columns
    )

    if missing:

        raise ValueError(

            f"Missing forecasting columns: {sorted(missing)}"
        )

    if len(data) != EXPECTED_MONTHS:

        raise ValueError(

            f"Expected {EXPECTED_MONTHS} reporting months."
        )

    if data[required].isna().any().any():

        raise ValueError(

            "Missing historical observations."
        )

    if data["month"].duplicated().any():

        raise ValueError(

            "Duplicate reporting months."
        )

    if not data["month"].is_monotonic_increasing:

        raise ValueError(

            "History must be chronological."
        )

    expected_dates = pd.date_range(

        start="2023-01-01",

        end="2025-12-01",

        freq="MS"
    )

    if list(data["month"]) != list(expected_dates):

        raise ValueError(

            "Missing or unexpected calendar months."
        )

    values = data[TARGETS].to_numpy(

        dtype=float
    )

    if not np.isfinite(values).all():

        raise ValueError(

            "Non-finite historical values."
        )

    if (values < 0).any():

        raise ValueError(

            "Negative business metrics detected."
        )

    return True

# Forecast generation

def generate_forecasts(history):

    values = np.asarray(

        history,

        dtype=float
    )

    if values.ndim != 1:

        raise ValueError(

            "Expected a one-dimensional time series."
        )

    if len(values) < SEASONAL_PERIOD:

        raise ValueError(

            "At least twelve historical months are required."
        )

    if not np.isfinite(values).all():

        raise ValueError(

            "Invalid time series observations."
        )

    if (values < 0).any():

        raise ValueError(

            "Historical values cannot be negative."
        )

    last = np.repeat(

        values[-1],

        HORIZON
    )

    mean3 = np.repeat(

        values[-3:].mean(),

        HORIZON
    )

    seasonal = values[

        -SEASONAL_PERIOD:

        -SEASONAL_PERIOD + HORIZON

    ].copy()

    recent = values[-6:]

    time_index = np.arange(6)

    slope, intercept = np.polyfit(

        time_index,

        recent,

        deg=1
    )

    future_index = np.arange(

        6,

        6 + HORIZON
    )

    trend6 = (

        intercept

        + slope * future_index
    )

    trend6 = np.maximum(

        0,

        trend6
    )

    return {

        "last": last,

        "mean3": mean3,

        "seasonal": seasonal,

        "trend6": trend6
    }

# Implement evaluation metrics

def calculate_forecast_metrics(actual, forecast):

    actual = np.asarray(

        actual,

        dtype=float
    )

    forecast = np.asarray(

        forecast,

        dtype=float
    )

    if actual.ndim != 1 or forecast.ndim != 1:

        raise ValueError(

            "Expected one-dimensional inputs."
        )

    if len(actual) == 0:

        raise ValueError(

            "No observations provided."
        )

    if len(actual) != len(forecast):

        raise ValueError(

            "Actual and forecast lengths differ."
        )

    if not np.isfinite(actual).all():

        raise ValueError(

            "Invalid actual values."
        )

    if not np.isfinite(forecast).all():

        raise ValueError(

            "Invalid forecast values."
        )

    errors = forecast - actual

    absolute_errors = np.abs(errors)

    mae = absolute_errors.mean()

    rmse = np.sqrt(

        np.mean(errors ** 2)
    )

    denominator = np.abs(actual).sum()

    wape = (

        absolute_errors.sum()

        / denominator

        * 100

        if denominator > 0

        else float("nan")
    )

    bias = errors.mean()

    return {

        "mae": float(mae),

        "rmse": float(rmse),

        "wape_pct": float(wape),

        "bias": float(bias)
    }

# Backtesting function

def backtest_target(data, target):

    if target not in TARGETS:

        raise ValueError(

            f"Unknown forecasting target: {target}"
        )

    values = data[target].to_numpy(

        dtype=float
    )

    development_end = len(data) - HORIZON

    records = []

    fold_number = 0

    for stop in range(

        INITIAL_TRAINING_MONTHS,

        development_end,

        HORIZON
    ):

        if stop + HORIZON > development_end:

            break

        fold_number += 1

        training = values[:stop]

        actual = values[

            stop:stop + HORIZON
        ]

        forecasts = generate_forecasts(training)

        for model, predicted in forecasts.items():

            for horizon in range(HORIZON):

                prediction = float(

                    predicted[horizon]
                )

                observed = float(

                    actual[horizon]
                )

                records.append({

                    "target": target,

                    "model": model,

                    "fold": fold_number,

                    "training_months": stop,

                    "training_end": data.iloc[

                        stop - 1

                    ]["month"],

                    "forecast_month": data.iloc[

                        stop + horizon

                    ]["month"],

                    "horizon": horizon + 1,

                    "actual": observed,

                    "forecast": prediction,

                    "error": prediction - observed,

                    "absolute_error": abs(

                        prediction - observed
                    )
                })

    if not records:

        raise ValueError(

            "Insufficient observations for backtesting."
        )

    return pd.DataFrame(records)

# model comparison

def compare_models(backtests):

    rows = []

    for (target, model), group in backtests.groupby(

        ["target", "model"]
    ):

        metrics = calculate_forecast_metrics(

            group["actual"],

            group["forecast"]
        )

        rows.append({

            "target": target,

            "model": model,

            "folds": group["fold"].nunique(),

            "predictions": len(group),

            **metrics
        })

    comparison = pd.DataFrame(rows)

    comparison = comparison.sort_values(

        ["target", "mae", "rmse", "model"]

    ).reset_index(drop=True)

    comparison["rank"] = (

        comparison.groupby("target")

        .cumcount() + 1
    )

    comparison["selected"] = (

        comparison["rank"] == 1
    )

    return comparison


def select_models(comparison):

    winners = comparison.loc[

        comparison["selected"]
    ]

    if winners["target"].duplicated().any():

        raise ValueError(

            "Multiple selected models for a target."
        )

    if set(winners["target"]) != set(TARGETS):

        raise ValueError(

            "Missing selected forecasting models."
        )

    return dict(

        zip(

            winners["target"],

            winners["model"]
        )
    )

# Evaluate the final historical quarter

def evaluate_holdout(data, selected_models):

    evaluation_rows = []

    prediction_rows = []

    historical = data.iloc[:-HORIZON]

    holdout = data.iloc[-HORIZON:]

    for target, model in selected_models.items():

        training_values = historical[

            target

        ].to_numpy(dtype=float)

        actual = holdout[

            target

        ].to_numpy(dtype=float)

        forecasts = generate_forecasts(

            training_values
        )

        predicted = forecasts[model]

        metrics = calculate_forecast_metrics(

            actual,

            predicted
        )

        baseline_metrics = calculate_forecast_metrics(

            actual,

            forecasts["last"]
        )

        baseline_mae = baseline_metrics["mae"]

        improvement = (

            (

                baseline_mae - metrics["mae"]

            )

            / baseline_mae

            * 100

            if baseline_mae > 0

            else float("nan")
        )

        evaluation_rows.append({

            "target": target,

            "selected_model": model,

            **metrics,

            "naive_mae": baseline_mae,

            "improvement_vs_naive_pct": improvement
        })

        for index in range(HORIZON):

            prediction_rows.append({

                "target": target,

                "model": model,

                "month": holdout.iloc[index]["month"],

                "actual": actual[index],

                "forecast": predicted[index],

                "error": (

                    predicted[index] - actual[index]
                )
            })

    return (

        pd.DataFrame(evaluation_rows),

        pd.DataFrame(prediction_rows)
    )

# Generate error-based scenarios

def calculate_error_margin(

    backtests,

    target,

    model,

    horizon,

    quantile=0.90
):

    if not 0 < quantile <= 1:

        raise ValueError(

            "Invalid error quantile."
        )

    subset = backtests.loc[

        (backtests["target"] == target)

        & (backtests["model"] == model)

        & (backtests["horizon"] == horizon)
    ]

    if subset.empty:

        raise ValueError(

            "No historical forecast errors available."
        )

    return float(

        subset["absolute_error"].quantile(

            quantile
        )
    )

# Final forecasting function

def forecast_future(

    data,

    selected_models,

    backtests
):

    last_month = data["month"].max()

    future_months = pd.date_range(

        start=last_month + pd.offsets.MonthBegin(1),

        periods=HORIZON,

        freq="MS"
    )

    rows = []

    for target, model in selected_models.items():

        history = data[target].to_numpy(

            dtype=float
        )

        predictions = generate_forecasts(

            history

        )[model]

        for index, month in enumerate(future_months):

            forecast = float(

                predictions[index]
            )

            margin = calculate_error_margin(

                backtests,

                target,

                model,

                index + 1
            )

            rows.append({

                "target": target,

                "model": model,

                "forecast_month": month,

                "horizon": index + 1,

                "lower_scenario": max(

                    0,

                    forecast - margin
                ),

                "base_forecast": forecast,

                "upper_scenario": forecast + margin,

                "historical_error_margin": margin
            })

    return pd.DataFrame(rows)

# Quarterly aggregation

def summarize_quarter(future):

    rows = []

    for target, group in future.groupby("target"):

        group = group.sort_values(

            "forecast_month"
        )

        if len(group) != HORIZON:

            raise ValueError(

                f"Incomplete forecast for {target}."
            )

        if target == "mrr_usd":

            lower = group.iloc[-1]["lower_scenario"]

            base = group.iloc[-1]["base_forecast"]

            upper = group.iloc[-1]["upper_scenario"]

            aggregation = "Quarter-end balance"

        else:

            lower = group["lower_scenario"].sum()

            base = group["base_forecast"].sum()

            upper = group["upper_scenario"].sum()

            aggregation = "Quarterly total"

        rows.append({

            "target": target,

            "metric": LABELS[target],

            "model": group.iloc[0]["model"],

            "aggregation": aggregation,

            "lower_scenario": lower,

            "base_forecast": base,

            "upper_scenario": upper
        })

    return pd.DataFrame(rows)

# Validate generated forecasts

def validate_forecasts(future):

    if len(future) != len(TARGETS) * HORIZON:

        raise ValueError(

            "Unexpected forecast record count."
        )

    if set(future["target"]) != set(TARGETS):

        raise ValueError(

            "Missing forecast targets."
        )

    if future.duplicated(

        ["target", "forecast_month"]

    ).any():

        raise ValueError(

            "Duplicate future forecasts."
        )

    columns = [

        "lower_scenario",

        "base_forecast",

        "upper_scenario"
    ]

    values = future[columns].to_numpy(

        dtype=float
    )

    if not np.isfinite(values).all():

        raise ValueError(

            "Invalid future forecast values."
        )

    if (values < 0).any():

        raise ValueError(

            "Negative forecasts detected."
        )

    if (

        future["lower_scenario"]

        > future["base_forecast"]

    ).any():

        raise ValueError(

            "Lower scenario exceeds base forecast."
        )

    if (

        future["base_forecast"]

        > future["upper_scenario"]

    ).any():

        raise ValueError(

            "Base forecast exceeds upper scenario."
        )

    expected_months = list(

        pd.date_range(

            "2026-01-01",

            periods=HORIZON,

            freq="MS"
        )
    )

    for target in TARGETS:

        months = sorted(

            future.loc[

                future["target"] == target,

                "forecast_month"
            ].tolist()
        )

        if months != expected_months:

            raise ValueError(

                f"Incorrect forecast months for {target}."
            )

    return True

# Automated forecast visualizations

def plot_forecast(

    data,

    future,

    target,

    chart_number
):

    history = data[["month", target]].copy()

    predictions = future.loc[

        future["target"] == target

    ].sort_values("forecast_month")

    fig, ax = plt.subplots(

        figsize=(13, 6)
    )

    ax.plot(

        history["month"],

        history[target],

        color="#2563EB",

        linewidth=2.3,

        label="Historical observations"
    )

    forecast_dates = [

        history.iloc[-1]["month"],

        *predictions["forecast_month"].tolist()
    ]

    forecast_values = [

        history.iloc[-1][target],

        *predictions["base_forecast"].tolist()
    ]

    ax.plot(

        forecast_dates,

        forecast_values,

        color="#0D9488",

        linewidth=2.5,

        linestyle="--",

        marker="o",

        label="Base forecast"
    )

    ax.fill_between(

        predictions["forecast_month"],

        predictions["lower_scenario"].to_numpy(

            dtype=float
        ),

        predictions["upper_scenario"].to_numpy(

            dtype=float
        ),

        color="#0D9488",

        alpha=0.15,

        label="Historical error scenario range"
    )

    ax.axvline(

        history.iloc[-1]["month"],

        color="#64748B",

        linestyle=":",

        linewidth=1.5
    )

    model = predictions.iloc[0]["model"]

    ax.set_title(

        f"{LABELS[target]} Forecast — {model}",

        fontsize=15,

        fontweight="bold"
    )

    if target in CURRENCY_TARGETS:

        ax.yaxis.set_major_formatter(

            StrMethodFormatter("${x:,.0f}")
        )

        ax.set_ylabel("USD")

    else:

        ax.yaxis.set_major_formatter(

            StrMethodFormatter("{x:,.0f}")
        )

        ax.set_ylabel(LABELS[target])

    ax.grid(

        alpha=0.2
    )

    ax.legend()

    fig.autofmt_xdate()

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / f"{chart_number:02d}_{target}.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Forecast model comparison chart

def plot_model_comparison(comparison):

    chart = comparison.pivot(

        index="target",

        columns="model",

        values="wape_pct"
    )

    chart = chart.reindex(

        index=TARGETS,

        columns=MODELS
    )

    chart.index = [

        LABELS[target]

        for target in chart.index
    ]

    chart.columns = [

        "Last observation",

        "Moving average",

        "Seasonal naive",

        "Linear trend"
    ]

    ax = chart.plot(

        kind="bar",

        figsize=(15, 7),

        color=[

            "#64748B",

            "#2563EB",

            "#0D9488",

            "#D97706"
        ],

        width=0.8
    )

    ax.set_title(

        "Historical Forecast Error by Model",

        fontsize=16,

        fontweight="bold"
    )

    ax.set_ylabel("WAPE (%)")

    ax.set_xlabel("Business metric")

    ax.tick_params(

        axis="x",

        rotation=25
    )

    ax.grid(

        axis="y",

        alpha=0.2
    )

    ax.legend(ncol=2)

    fig = ax.get_figure()

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "07_model_comparison.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Save forecasting configuration

def save_forecasting_configuration(

    data,

    selected_models
):

    configuration = {

        "version": "1.0.0",

        "frequency": "monthly",

        "history_start": str(

            data["month"].min().date()
        ),

        "history_end": str(

            data["month"].max().date()
        ),

        "forecast_horizon_months": HORIZON,

        "seasonal_period": SEASONAL_PERIOD,

        "initial_training_months": INITIAL_TRAINING_MONTHS,

        "model_selection_metric": "mae",

        "selected_models": selected_models,

        "scenario_error_quantile": 0.90,

        "scenario_type": (

            "Historical absolute error scenarios"
        ),

        "targets": TARGETS
    }

    path = MODEL_DIR / "forecast_configuration.json"

    with path.open(

        "w",

        encoding="utf-8"

    ) as file:

        json.dump(

            configuration,

            file,

            indent=4
        )


# Main forecasting execution pipeline

def main():

    print("=" * 75)

    print("IM CLOUD TECHNOLOGIES")

    print("BUSINESS TIME-SERIES FORECASTING")

    print("=" * 75)

    REPORT_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    CHART_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    MODEL_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    print("\nLoading historical observations...")

    data = load_history()

    validate_history(data)

    print("Historical data validation: PASS")

    print(f"Historical months: {len(data)}")

    print(f"Forecasting targets: {len(TARGETS)}")

    print(f"Candidate models: {len(MODELS)}")

    print("\nRunning expanding-window backtesting...")

    backtests = pd.concat(

        [

            backtest_target(data, target)

            for target in TARGETS
        ],

        ignore_index=True
    )

    print(

        f"Backtesting predictions: {len(backtests):,}"
    )

    comparison = compare_models(backtests)

    selected_models = select_models(comparison)

    print("\nSELECTED MODELS")

    selected = comparison.loc[

        comparison["selected"]
    ]

    print(

        selected[[

            "target",

            "model",

            "mae",

            "rmse",

            "wape_pct",

            "bias"

        ]].round(3).to_string(index=False)
    )

    print("\nEvaluating held-out quarter...")

    holdout_metrics, holdout_predictions = (

        evaluate_holdout(

            data,

            selected_models
        )
    )

    print("\nHELD-OUT PERFORMANCE")

    print(

        holdout_metrics.round(3).to_string(

            index=False
        )
    )

    print("\nGenerating Q1 2026 forecasts...")

    future = forecast_future(

        data,

        selected_models,

        backtests
    )

    validate_forecasts(future)

    quarterly = summarize_quarter(future)

    reports = {

        "historical_monthly_metrics": data,

        "backtesting_predictions": backtests,

        "forecast_model_comparison": comparison,

        "holdout_metrics": holdout_metrics,

        "holdout_predictions": holdout_predictions,

        "monthly_forecasts": future,

        "quarterly_forecast_summary": quarterly
    }

    for name, frame in reports.items():

        frame.to_csv(

            REPORT_DIR / f"{name}.csv",

            index=False,

            float_format="%.6f"
        )

    save_forecasting_configuration(

        data,

        selected_models
    )

    print("\nGenerating visualizations...")

    for number, target in enumerate(

        TARGETS,

        start=1
    ):

        plot_forecast(

            data,

            future,

            target,

            number
        )

    plot_model_comparison(comparison)

    print("\nMONTHLY FORECASTS")

    table = future.pivot(

        index="target",

        columns="forecast_month",

        values="base_forecast"
    )

    table.columns = [

        column.strftime("%Y-%m")

        for column in table.columns
    ]

    print(

        table.round(2).to_string()
    )

    print("\nQUARTERLY BUSINESS FORECAST")

    print(

        quarterly[[

            "metric",

            "model",

            "lower_scenario",

            "base_forecast",

            "upper_scenario"

        ]].round(2).to_string(index=False)
    )

    print("\nSUMMARY")

    print(f"Models evaluated: {len(comparison)}")

    print(f"Forecast records: {len(future)}")

    print(f"Reports generated: {len(reports)}")

    print("Charts generated: 7")

    print("Forecast validation: PASS")

    print("Forecast configuration saved.")

    print("Report directory:", REPORT_DIR)

    print("\nBUSINESS FORECASTING COMPLETED")


if __name__ == "__main__":

    main()
    
