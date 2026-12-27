# imports and configuration

import joblib
import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from src.features.lead_features import (

    FEATURES,

    MODEL_DIR,

    REPORT_DIR,

    CATEGORICAL_FEATURES,

    NUMERICAL_FEATURES
)

from src.machine_learning.lead_model_training import (

    load_partition,

    predict_probability
)

from src.machine_learning.lead_model_evaluation import (

    apply_calibration,

    select_top_leads
)


PREDICTION_DIR = REPORT_DIR / "predictions"

# Load and validate the saved model

def load_model():

    path = MODEL_DIR / "lead_scoring_model.joblib"

    if not path.exists():

        raise FileNotFoundError(path)

    bundle = joblib.load(path)

    required = {

        "model_name",

        "pipeline",

        "calibrator",

        "features",

        "sales_capacity",

        "version"
    }

    if not required.issubset(bundle):

        raise ValueError(
            "Incomplete model bundle."
        )

    if bundle["features"] != FEATURES:

        raise ValueError(
            "Model feature configuration mismatch."
        )

    return bundle

# Batch scoring

def score_leads(data, bundle):

    if data.empty:

        raise ValueError(
            "No leads provided."
        )

    required = ["lead_id"] + FEATURES

    missing = set(required).difference(data.columns)

    if missing:

        raise ValueError(

            f"Missing prediction features: {sorted(missing)}"
        )

    if data[required].isna().any().any():

        raise ValueError(
            "Missing lead prediction values."
        )

    if data["lead_id"].duplicated().any():

        raise ValueError(
            "Duplicate lead identifiers."
        )

    raw_probabilities = predict_probability(

        bundle["pipeline"],

        data
    )

    probabilities = apply_calibration(

        raw_probabilities,

        bundle["calibrator"]
    )

    if not np.isfinite(probabilities).all():

        raise ValueError(
            "Invalid predicted probabilities."
        )

    result = data[[

        "lead_id",

        "channel",

        "device",

        "service",

        "industry"

    ]].copy()

    result["conversion_probability"] = probabilities

    result["lead_score"] = probabilities * 100

    result = result.sort_values(

        ["conversion_probability", "lead_id"],

        ascending=[False, True]

    ).reset_index(drop=True)

    result["priority_rank"] = result.index + 1

    high_count = int(

        len(result) * bundle["sales_capacity"]
    )

    medium_limit = int(len(result) * 0.50)

    result["priority"] = "Low"

    result.loc[

        result["priority_rank"] <= medium_limit,

        "priority"

    ] = "Medium"

    result.loc[

        result["priority_rank"] <= high_count,

        "priority"

    ] = "High"

    actions = {

        "High": "Prioritize sales follow-up",

        "Medium": "Targeted lead nurturing",

        "Low": "Standard nurture sequence"
    }

    result["recommended_action"] = (

        result["priority"].map(actions)
    )

    return result

# SHAP explainability

def explain_leads(

    bundle,

    train,

    leads,

    sample_size=30
):

    import shap

    if sample_size <= 0:

        raise ValueError(
            "Explanation sample must be positive."
        )

    if leads.empty or train.empty:

        raise ValueError(
            "Explanation datasets cannot be empty."
        )

    pipeline = bundle["pipeline"]

    preprocessor = pipeline.steps[0][1]

    estimator = pipeline.steps[-1][1]

    background = train[FEATURES].sample(

        n=min(30, len(train)),

        random_state=42
    )

    sample = leads.sample(

        n=min(sample_size, len(leads)),

        random_state=42
    )

    background_encoded = preprocessor.transform(

        background
    )

    sample_encoded = preprocessor.transform(

        sample[FEATURES]
    )

    feature_names = list(sample_encoded.columns)

    def probability_function(values):

        frame = pd.DataFrame(

            values,

            columns=feature_names
        )

        raw = estimator.predict_proba(frame)[:, 1]

        return apply_calibration(

            raw,

            bundle["calibrator"]
        )

    explainer = shap.Explainer(

        probability_function,

        background_encoded,

        algorithm="permutation",

        seed=42
    )

    explanation = explainer(

        sample_encoded,

        max_evals=3 * (

            2 * sample_encoded.shape[1] + 1
        )
    )

    contributions = pd.DataFrame(

        explanation.values,

        columns=feature_names
    )

    predicted = probability_function(

        sample_encoded.to_numpy()
    )

    reconstructed = (

        explanation.base_values

        + contributions.sum(axis=1).to_numpy()
    )

    if not np.allclose(

        predicted,

        reconstructed,

        atol=1e-6
    ):

        raise ValueError(
            "SHAP additivity validation failed."
        )

    grouped = pd.DataFrame(

        index=contributions.index
    )

    for feature in CATEGORICAL_FEATURES:

        matching = [

            column

            for column in feature_names

            if column.startswith(

                f"categorical__{feature}_"
            )
        ]

        grouped[feature] = contributions[

            matching

        ].sum(axis=1)

    for feature in NUMERICAL_FEATURES:

        grouped[feature] = contributions[

            f"numerical__{feature}"
        ]

    if not np.allclose(

        grouped.sum(axis=1).to_numpy(),

        contributions.sum(axis=1).to_numpy(),

        atol=1e-6
    ):

        raise ValueError(
            "Grouped SHAP reconciliation failed."
        )

    importance = (

        grouped.abs()

        .mean()

        .sort_values(ascending=False)

        .rename("mean_absolute_shap")

        .rename_axis("feature")

        .reset_index()
    )

    total = importance[

        "mean_absolute_shap"

    ].sum()

    if total > 0:

        importance["importance_share_pct"] = (

            importance["mean_absolute_shap"]

            / total

            * 100
        )

    else:

        importance["importance_share_pct"] = 0.0

    grouped.insert(

        0,

        "lead_id",

        sample["lead_id"].to_numpy()
    )

    grouped["base_probability"] = (

        explanation.base_values
    )

    grouped["predicted_probability"] = predicted

    return importance, grouped

# SHAP feature importance visualization

def plot_feature_importance(importance):

    data = importance.sort_values(

        "importance_share_pct"
    )

    fig, ax = plt.subplots(

        figsize=(12, 7)
    )

    bars = ax.barh(

        data["feature"],

        data["importance_share_pct"],

        color="#0D9488"
    )

    ax.bar_label(

        bars,

        fmt="%.2f%%",

        padding=5
    )

    ax.margins(x=0.2)

    ax.set_title(

        "Lead Conversion Prediction — SHAP Feature Importance",

        fontsize=15,

        fontweight="bold"
    )

    ax.set_xlabel(

        "Share of mean absolute SHAP contributions (%)"
    )

    ax.grid(

        axis="x",

        alpha=0.2
    )

    fig.tight_layout()

    fig.savefig(

        PREDICTION_DIR / "01_shap_feature_importance.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Execute batch prediction

def main():

    print("=" * 75)

    print("IM CLOUD TECHNOLOGIES")

    print("LEAD SCORING AND EXPLAINABILITY")

    print("=" * 75)

    PREDICTION_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    bundle = load_model()

    pending = load_partition("pending")

    train = load_partition("train")

    print(f"Selected model: {bundle['model_name']}")

    print(f"Pending leads: {len(pending):,}")

    scores = score_leads(

        pending,

        bundle
    )

    if len(scores) != len(pending):

        raise ValueError(
            "Prediction reconciliation failed."
        )

    priority_summary = (

        scores.groupby("priority")

        .agg(

            leads=("lead_id", "count"),

            avg_score=("lead_score", "mean"),

            min_score=("lead_score", "min"),

            max_score=("lead_score", "max"),

            expected_conversions=(

                "conversion_probability",

                "sum"
            )
        )

        .reset_index()
    )

    print("\nGenerating SHAP explanations...")

    importance, explanations = explain_leads(

        bundle,

        train,

        pending
    )

    reports = {

        "pending_lead_scores": scores,

        "lead_priority_summary": priority_summary,

        "shap_feature_importance": importance,

        "shap_lead_explanations": explanations
    }

    for name, frame in reports.items():

        frame.to_csv(

            PREDICTION_DIR / f"{name}.csv",

            index=False,

            float_format="%.10g"
        )

    plot_feature_importance(importance)

    print("\nLEAD PRIORITY SUMMARY")

    print(

        priority_summary.round(3).to_string(index=False)
    )

    print("\nTOP TEN LEADS")

    print(

        scores[[

            "lead_id",

            "channel",

            "device",

            "lead_score",

            "priority"

        ]].head(10).round(2).to_string(index=False)
    )

    print("\nSHAP FEATURE IMPORTANCE")

    print(

        importance.round(5).to_string(index=False)
    )

    print("\nSUMMARY")

    print(f"Leads scored: {len(scores):,}")

    print(

        "High-priority leads:",

        int(scores["priority"].eq("High").sum())
    )

    print("Prediction reconciliation: PASS")

    print("SHAP additivity validation: PASS")

    print("Grouped SHAP reconciliation: PASS")

    print("\nLEAD SCORING COMPLETED")


if __name__ == "__main__":

    main()
    