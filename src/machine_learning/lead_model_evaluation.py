# Imports and configuration

import json
import joblib
import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from scipy.special import logit

from sklearn.linear_model import LogisticRegression

from sklearn.metrics import (

    average_precision_score,

    roc_auc_score,

    brier_score_loss,

    log_loss,

    precision_score,

    recall_score,

    f1_score,

    confusion_matrix,

    precision_recall_curve,

    roc_curve
)

from sklearn.calibration import calibration_curve

from src.features.lead_features import (

    FEATURES,

    TARGET,

    MODEL_DIR,

    REPORT_DIR
)

from src.machine_learning.lead_model_training import (

    TRAINING_DIR,

    load_partition,

    predict_probability
)


EVALUATION_DIR = REPORT_DIR / "evaluation"

CHART_DIR = EVALUATION_DIR / "charts"


SALES_CAPACITY = 0.20

# Probability calibration

def probability_logits(probabilities):

    probabilities = np.asarray(

        probabilities,

        dtype=float
    )

    if not np.isfinite(probabilities).all():

        raise ValueError(
            "Invalid probability values."
        )

    if (

        (probabilities < 0)

        | (probabilities > 1)

    ).any():

        raise ValueError(
            "Probabilities must be between zero and one."
        )

    clipped = np.clip(

        probabilities,

        1e-6,

        1 - 1e-6
    )

    return logit(clipped).reshape(-1, 1)


def fit_calibrator(oof):

    if oof["lead_id"].duplicated().any():

        raise ValueError(
            "Duplicate calibration observations."
        )

    if oof["actual"].nunique() != 2:

        raise ValueError(
            "Calibration requires two classes."
        )

    calibrator = LogisticRegression(

        alpha=0.001,

        max_iter=1000
    )

    calibrator.fit(

        probability_logits(oof["probability"]),

        oof["actual"]
    )

    return calibrator


def apply_calibration(probabilities, calibrator):

    if calibrator is None:

        return np.asarray(probabilities)

    return calibrator.predict_proba(

        probability_logits(probabilities)

    )[:, 1]

# Model evaluation metrics

def probability_metrics(actual, probabilities):

    return {

        "roc_auc": roc_auc_score(

            actual,

            probabilities
        ),

        "average_precision": average_precision_score(

            actual,

            probabilities
        ),

        "brier_score": brier_score_loss(

            actual,

            probabilities
        ),

        "log_loss": log_loss(

            actual,

            probabilities,

            labels=[0, 1]
        )
    }

# Sales capacity prioritization

def select_top_leads(probabilities, capacity):

    probabilities = np.asarray(

        probabilities,

        dtype=float
    )

    if len(probabilities) == 0:

        raise ValueError(
            "No leads available."
        )

    if not 0 < capacity <= 1:

        raise ValueError(
            "Capacity must be between zero and one."
        )

    probability_logits(probabilities)

    count = int(

        len(probabilities) * capacity
    )

    if count == 0:

        raise ValueError(
            "Capacity selects zero leads."
        )

    ranking = np.argsort(

        -probabilities,

        kind="stable"
    )

    selected = np.zeros(

        len(probabilities),

        dtype=int
    )

    selected[ranking[:count]] = 1

    return selected

# Calculate sales decision peformance

def capacity_metrics(actual, probabilities, capacity):

    actual = np.asarray(actual, dtype=int)

    probabilities = np.asarray(

        probabilities,

        dtype=float
    )

    if len(actual) != len(probabilities):

        raise ValueError(
            "Prediction and outcome counts differ."
        )

    if not np.isin(actual, [0, 1]).all():

        raise ValueError(
            "Invalid outcome labels."
        )

    selected = select_top_leads(

        probabilities,

        capacity
    )

    tn, fp, fn, tp = confusion_matrix(

        actual,

        selected,

        labels=[0, 1]

    ).ravel()

    baseline = actual.mean()

    precision = precision_score(

        actual,

        selected,

        zero_division=0
    )

    expected_random = selected.sum() * baseline

    return {

        "capacity_pct": capacity * 100,

        "total_leads": len(actual),

        "selected_leads": int(selected.sum()),

        "actual_customers": int(actual.sum()),

        "identified_customers": int(tp),

        "missed_customers": int(fn),

        "false_positives": int(fp),

        "true_negatives": int(tn),

        "precision": precision,

        "recall": recall_score(

            actual,

            selected,

            zero_division=0
        ),

        "f1_score": f1_score(

            actual,

            selected,

            zero_division=0
        ),

        "baseline_conversion": baseline,

        "expected_random_customers": expected_random,

        "additional_identified_vs_random": (

            tp - expected_random
        ),

        "lift": (

            precision / baseline

            if baseline > 0

            else float("nan")
        )
    }

# Create capacity scenarios

def analyze_capacity(actual, probabilities):

    capacities = [

        0.05,

        0.10,

        0.15,

        0.20,

        0.25,

        0.30,

        0.40,

        0.50,

        0.75,

        1.00
    ]

    rows = [

        capacity_metrics(

            actual,

            probabilities,

            capacity
        )

        for capacity in capacities
    ]

    return pd.DataFrame(rows)

# ROC, precision-recall, calibration and gains curves

def plot_model_evaluation(actual, probabilities):

    actual = np.asarray(actual)

    probabilities = np.asarray(probabilities)

    fig, axes = plt.subplots(

        2,

        2,

        figsize=(15, 11)
    )

    fpr, tpr, _ = roc_curve(

        actual,

        probabilities
    )

    auc = roc_auc_score(

        actual,

        probabilities
    )

    axes[0, 0].plot(

        fpr,

        tpr,

        color="#2563EB",

        linewidth=2.5,

        label=f"ROC-AUC = {auc:.3f}"
    )

    axes[0, 0].plot(

        [0, 1],

        [0, 1],

        "--",

        color="#64748B"
    )

    axes[0, 0].set_title("ROC Curve")

    axes[0, 0].set_xlabel("False positive rate")

    axes[0, 0].set_ylabel("True positive rate")

    axes[0, 0].legend()

    precision, recall, _ = precision_recall_curve(

        actual,

        probabilities
    )

    ap = average_precision_score(

        actual,

        probabilities
    )

    axes[0, 1].plot(

        recall,

        precision,

        color="#0D9488",

        linewidth=2,

        label=f"AP = {ap:.3f}"
    )

    axes[0, 1].axhline(

        actual.mean(),

        color="#64748B",

        linestyle="--",

        label="Baseline"
    )

    axes[0, 1].set_title("Precision-Recall Curve")

    axes[0, 1].set_xlabel("Recall")

    axes[0, 1].set_ylabel("Precision")

    axes[0, 1].legend()

    observed, predicted = calibration_curve(

        actual,

        probabilities,

        n_bins=10,

        strategy="quantile"
    )

    axes[1, 0].plot(

        predicted,

        observed,

        marker="o",

        color="#D97706",

        label="Model"
    )

    axes[1, 0].plot(

        [0, 1],

        [0, 1],

        "--",

        color="#64748B",

        label="Perfect calibration"
    )

    axes[1, 0].set_title("Probability Calibration")

    axes[1, 0].set_xlabel("Predicted probability")

    axes[1, 0].set_ylabel("Observed conversion")

    axes[1, 0].legend()

    order = np.argsort(

        -probabilities,

        kind="stable"
    )

    gains = np.concatenate([

        [0],

        np.cumsum(actual[order]) / actual.sum()
    ])

    population = np.linspace(

        0,

        1,

        len(gains)
    )

    axes[1, 1].plot(

        population,

        gains,

        color="#7C3AED",

        linewidth=2.5,

        label="Model ranking"
    )

    axes[1, 1].plot(

        [0, 1],

        [0, 1],

        "--",

        color="#64748B",

        label="Random selection"
    )

    axes[1, 1].set_title("Cumulative Gains")

    axes[1, 1].set_xlabel("Fraction of leads contacted")

    axes[1, 1].set_ylabel("Fraction of converters identified")

    axes[1, 1].legend()

    for axis in axes.flat:

        axis.grid(alpha=0.2)

    fig.suptitle(

        "Lead Scoring Model Evaluation",

        fontsize=18,

        fontweight="bold"
    )

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "01_model_evaluation.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Model comparison visualizations

def plot_model_comparison():

    ranking = pd.read_csv(

        TRAINING_DIR / "model_leaderboard.csv"
    )

    ranking = ranking.sort_values("mean_ap")

    colors = [

        "#0D9488"

        if rank == 1

        else "#2563EB"

        for rank in ranking["rank"]
    ]

    fig, ax = plt.subplots(

        figsize=(12, 7)
    )

    bars = ax.barh(

        ranking["model"],

        ranking["mean_ap"],

        color=colors
    )

    ax.bar_label(

        bars,

        fmt="%.4f",

        padding=5
    )

    ax.margins(x=0.15)

    ax.set_title(

        "Temporal Cross-Validation Model Comparison",

        fontsize=15,

        fontweight="bold"
    )

    ax.set_xlabel("Mean average precision")

    ax.grid(axis="x", alpha=0.2)

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "02_model_comparison.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Evaluation execution and model persistence

def main():

    print("=" * 75)

    print("IM CLOUD TECHNOLOGIES")

    print("LEAD SCORING EVALUATION AND CALIBRATION")

    print("=" * 75)

    CHART_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    candidate = joblib.load(

        MODEL_DIR / "lead_candidate.joblib"
    )

    pipeline = candidate["pipeline"]

    model_name = candidate["model_name"]

    oof = pd.read_parquet(

        TRAINING_DIR / "selected_model_oof.parquet"
    )

    validation = load_partition("validation")

    y_validation = validation[TARGET].astype(int)

    raw_validation = predict_probability(

        pipeline,

        validation
    )

    calibrator = fit_calibrator(oof)

    calibrated_validation = apply_calibration(

        raw_validation,

        calibrator
    )

    raw_brier = brier_score_loss(

        y_validation,

        raw_validation
    )

    calibrated_brier = brier_score_loss(

        y_validation,

        calibrated_validation
    )

    if calibrated_brier < raw_brier:

        selected_calibrator = calibrator

        method = "sigmoid"

    else:

        selected_calibrator = None

        method = "original"

    print("\nCALIBRATION COMPARISON")

    print(f"Original Brier: {raw_brier:.6f}")

    print(f"Calibrated Brier: {calibrated_brier:.6f}")

    print(f"Selected method: {method}")

    bundle = {

        "model_name": model_name,

        "pipeline": pipeline,

        "calibrator": selected_calibrator,

        "calibration_method": method,

        "features": FEATURES,

        "sales_capacity": SALES_CAPACITY,

        "prediction_horizon_days": 45,

        "version": "1.0.0"
    }

    joblib.dump(

        bundle,

        MODEL_DIR / "lead_scoring_model.joblib"
    )

    print("\nModel configuration frozen.")

    validation_probabilities = apply_calibration(

        raw_validation,

        selected_calibrator
    )

    validation_metrics = probability_metrics(

        y_validation,

        validation_probabilities
    )

    test = load_partition("test")

    y_test = test[TARGET].astype(int)

    raw_test = predict_probability(

        pipeline,

        test
    )

    test_probabilities = apply_calibration(

        raw_test,

        selected_calibrator
    )

    test_metrics = probability_metrics(

        y_test,

        test_probabilities
    )

    capacity_report = analyze_capacity(

        y_test,

        test_probabilities
    )

    policy = capacity_metrics(

        y_test,

        test_probabilities,

        SALES_CAPACITY
    )

    metrics = pd.DataFrame([

        {

            "partition": "validation",

            **validation_metrics
        },

        {

            "partition": "test",

            **test_metrics
        }
    ])

    predictions = test[[

        "lead_id",

        "created_at",

        TARGET

    ]].copy()

    predictions["probability"] = test_probabilities

    predictions["selected"] = select_top_leads(

        test_probabilities,

        SALES_CAPACITY
    )

    reports = {

        "evaluation_metrics": metrics,

        "sales_capacity_analysis": capacity_report,

        "selected_sales_policy": pd.DataFrame([policy]),

        "test_predictions": predictions
    }

    for name, frame in reports.items():

        frame.to_csv(

            EVALUATION_DIR / f"{name}.csv",

            index=False,

            float_format="%.10g"
        )

    configuration = {

        "model": model_name,

        "calibration": method,

        "original_validation_brier": float(raw_brier),

        "calibrated_validation_brier": float(

            calibrated_brier
        ),

        "sales_capacity": SALES_CAPACITY,

        "selection_metric": "average_precision",

        "model_version": "1.0.0"
    }

    with (

        MODEL_DIR / "lead_model_configuration.json"

    ).open("w", encoding="utf-8") as file:

        json.dump(

            configuration,

            file,

            indent=4
        )

    plot_model_evaluation(

        y_test,

        test_probabilities
    )

    plot_model_comparison()

    print("\nMODEL PERFORMANCE")

    print(

        metrics.round(5).to_string(index=False)
    )

    print("\nSALES CAPACITY ANALYSIS")

    print(

        capacity_report[[

            "capacity_pct",

            "selected_leads",

            "identified_customers",

            "precision",

            "recall",

            "lift"

        ]].round(4).to_string(index=False)
    )

    print("\nSELECTED SALES POLICY")

    for key, value in policy.items():

        print(f"{key:<35} {value:.4f}")

    print("\nMODEL EVALUATION COMPLETED")


if __name__ == "__main__":

    main()
