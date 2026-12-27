# Configuration

from pathlib import Path

import joblib
import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from sklearn.ensemble import IsolationForest

from src.analytics.exploratory_analysis import (

    load_datasets
)

from src.forecasting.business_forecasting import (

    load_history,

    validate_history
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORT_DIR = (

    PROJECT_ROOT

    / "reports"

    / "analytics"

    / "anomalies"
)

CHART_DIR = REPORT_DIR / "charts"

MODEL_DIR = (

    PROJECT_ROOT

    / "models"

    / "anomaly_detection"
)


BASELINE_MONTHS = 24

CONTAMINATION = 0.05

RANDOM_STATE = 42


MONITORING_FEATURES = [

    "sessions",

    "new_leads",

    "spend_usd",

    "lead_rate_pct",

    "unpaid_pct"
]

# Prepare monitoring features

def prepare_monitoring_features(history):

    data = history.copy()

    data = data.sort_values(

        "month"

    ).reset_index(drop=True)

    if data["month"].duplicated().any():

        raise ValueError(
            "Duplicate reporting months."
        )

    if (data["sessions"] <= 0).any():

        raise ValueError(
            "Sessions must be positive."
        )

    if (data["invoiced_usd"] <= 0).any():

        raise ValueError(
            "Invoiced value must be positive."
        )

    data["lead_rate_pct"] = (

        data["new_leads"]

        / data["sessions"]

        * 100
    )

    data["unpaid_pct"] = (

        data["unpaid_usd"]

        / data["invoiced_usd"]

        * 100
    )

    values = data[MONITORING_FEATURES].to_numpy(

        dtype=float
    )

    if not np.isfinite(values).all():

        raise ValueError(
            "Invalid monitoring features."
        )

    if (values < 0).any():

        raise ValueError(
            "Negative monitoring feature."
        )

    return data

# Statistical anomaly detection

def calculate_iqr_limits(baseline):

    q1 = baseline[MONITORING_FEATURES].quantile(

        0.25
    )

    q3 = baseline[MONITORING_FEATURES].quantile(

        0.75
    )

    iqr = q3 - q1

    limits = pd.DataFrame({

        "q1": q1,

        "q3": q3,

        "iqr": iqr,

        "lower_limit": q1 - 1.5 * iqr,

        "upper_limit": q3 + 1.5 * iqr
    })

    limits.index.name = "feature"

    return limits


def detect_statistical_flags(monitoring, limits):

    values = monitoring[MONITORING_FEATURES]

    below = values.lt(

        limits["lower_limit"],

        axis="columns"
    )

    above = values.gt(

        limits["upper_limit"],

        axis="columns"
    )

    return below | above

# Isolation Forest training

def train_anomaly_detector(baseline):

    model = IsolationForest(

        n_estimators=150,

        contamination=CONTAMINATION,

        random_state=RANDOM_STATE,

        n_jobs=1
    )

    model.fit(

        baseline[MONITORING_FEATURES]
    )

    return model

# Combine both detection methods

def detect_anomalies(history):

    data = prepare_monitoring_features(history)

    if len(data) <= BASELINE_MONTHS:

        raise ValueError(
            "Insufficient monitoring history."
        )

    baseline = data.iloc[

        :BASELINE_MONTHS

    ].copy()

    monitoring = data.iloc[

        BASELINE_MONTHS:

    ].copy()

    if baseline["month"].max() >= monitoring["month"].min():

        raise ValueError(
            "Temporal monitoring overlap."
        )

    model = train_anomaly_detector(

        baseline
    )

    limits = calculate_iqr_limits(

        baseline
    )

    statistical_flags = detect_statistical_flags(

        monitoring,

        limits
    )

    monitoring["isolation_prediction"] = model.predict(

        monitoring[MONITORING_FEATURES]
    )

    monitoring["isolation_anomaly"] = (

        monitoring["isolation_prediction"] == -1
    )

    monitoring["risk_score"] = (

        -model.decision_function(

            monitoring[MONITORING_FEATURES]
        )
    )

    monitoring["statistical_flag_count"] = (

        statistical_flags.sum(axis=1)
    )

    monitoring["flagged_metrics"] = (

        statistical_flags.apply(

            lambda row: ", ".join(

                row.index[row]
            ),

            axis=1
        )
    )

    monitoring["requires_review"] = (

        monitoring["isolation_anomaly"]

        | (monitoring["statistical_flag_count"] > 0)
    )

    monitoring["severity"] = "Normal"

    monitoring.loc[

        monitoring["requires_review"],

        "severity"

    ] = "Medium"

    monitoring.loc[

        monitoring["isolation_anomaly"]

        & (monitoring["statistical_flag_count"] > 0),

        "severity"

    ] = "High"

    return monitoring, limits, model

# Budget violation detection

def detect_budget_violations(channel_month):

    data = channel_month.copy()

    if data.duplicated(

        ["channel_id", "month"]

    ).any():

        raise ValueError(
            "Duplicate channel-month records."
        )

    if (

        data[["spend_usd", "budget_usd"]] < 0

    ).any().any():

        raise ValueError(
            "Negative historical budget or spending."
        )

    data["excess_spend_usd"] = (

        data["spend_usd"]

        - data["budget_usd"]

    ).clip(lower=0)

    data["overspend_pct"] = (

        data["excess_spend_usd"]

        / data["budget_usd"].replace(

            0,

            float("nan")
        )

        * 100
    )

    violations = data.loc[

        data["excess_spend_usd"] > 0

    ].copy()

    violations["severity"] = "Medium"

    violations.loc[

        (violations["overspend_pct"] >= 20)

        | (violations["budget_usd"] == 0),

        "severity"

    ] = "High"

    return violations.sort_values(

        "excess_spend_usd",

        ascending=False
    )

# Anomaly visualization

def plot_anomalies(history, monitoring):

    history = prepare_monitoring_features(history)

    fig, axes = plt.subplots(

        3,

        1,

        figsize=(14, 12),

        sharex=True
    )

    metrics = [

        ("sessions", "Website Sessions"),

        ("new_leads", "New Leads"),

        ("spend_usd", "Marketing Spend (USD)")
    ]

    flagged = monitoring.loc[

        monitoring["requires_review"]
    ]

    for axis, (metric, label) in zip(

        axes,

        metrics
    ):

        axis.plot(

            history["month"],

            history[metric],

            color="#2563EB",

            linewidth=2,

            label="Historical observations"
        )

        axis.scatter(

            flagged["month"],

            flagged[metric],

            color="#DC2626",

            s=85,

            zorder=5,

            label="Review required"
        )

        axis.axvline(

            monitoring["month"].min(),

            color="#64748B",

            linestyle="--",

            label="Monitoring begins"
        )

        axis.set_ylabel(label)

        axis.grid(alpha=0.2)

        axis.legend()

    fig.suptitle(

        "Marketing Performance Anomaly Monitoring",

        fontsize=17,

        fontweight="bold"
    )

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "01_marketing_anomalies.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Execute the anomaly pipeline

def main():

    print("=" * 75)

    print("IM CLOUD TECHNOLOGIES")

    print("MARKETING ANOMALY AND RISK DETECTION")

    print("=" * 75)

    CHART_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    MODEL_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    history = load_history()

    validate_history(history)

    channel_month = load_datasets()[

        "channel_month"
    ]

    monitoring, limits, model = detect_anomalies(

        history
    )

    alerts = monitoring.loc[

        monitoring["requires_review"]

    ].copy()

    violations = detect_budget_violations(

        channel_month
    )

    reports = {

        "monthly_risk_monitoring": monitoring,

        "monthly_anomaly_alerts": alerts,

        "historical_iqr_limits": limits.reset_index(),

        "budget_violations": violations
    }

    for name, frame in reports.items():

        frame.to_csv(

            REPORT_DIR / f"{name}.csv",

            index=False,

            float_format="%.6f"
        )

    joblib.dump(

        {

            "model": model,

            "features": MONITORING_FEATURES,

            "limits": limits,

            "baseline_months": BASELINE_MONTHS
        },

        MODEL_DIR / "marketing_anomaly_detector.joblib"
    )

    plot_anomalies(history, monitoring)

    print("\nMONTHLY ANOMALIES")

    print(

        alerts[[

            "month",

            "risk_score",

            "flagged_metrics",

            "severity"

        ]].to_string(index=False)
    )

    print("\nTOP BUDGET VIOLATIONS")

    print(

        violations[[

            "month",

            "channel",

            "excess_spend_usd",

            "severity"

        ]].head(10).to_string(index=False)
    )

    print("\nSUMMARY")

    print(f"Baseline months: {BASELINE_MONTHS}")

    print(f"Monitoring months: {len(monitoring)}")

    print(f"Monthly alerts: {len(alerts)}")

    print(f"Budget violations: {len(violations)}")

    print(f"Reports generated: {len(reports)}")

    print("Model saved successfully.")

    print("\nANOMALY DETECTION COMPLETED")


if __name__ == "__main__":

    main()