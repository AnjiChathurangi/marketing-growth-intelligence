# Imports and configuration

from pathlib import Path

import joblib
import pandas as pd

from sklearn.base import clone

from sklearn.dummy import DummyClassifier

from sklearn.linear_model import LogisticRegression

from sklearn.tree import DecisionTreeClassifier

from sklearn.ensemble import (

    RandomForestClassifier,

    GradientBoostingClassifier
)

from sklearn.pipeline import make_pipeline

from sklearn.metrics import (

    average_precision_score,

    roc_auc_score,

    brier_score_loss
)

from xgboost import XGBClassifier

from lightgbm import LGBMClassifier

from src.features.lead_features import (

    FEATURES,

    TARGET,

    FEATURE_DIR,

    MODEL_DIR,

    REPORT_DIR,

    HORIZON_DAYS,

    build_preprocessor,

    validate_feature_schema
)


RANDOM_STATE = 42


CV_STARTS = [

    "2024-02-01",

    "2024-05-01",

    "2024-08-01"
]


TRAINING_DIR = REPORT_DIR / "training"

# Load raw feature partitions

def load_partition(name):

    allowed = {

        "train",

        "validation",

        "test",

        "pending"
    }

    if name not in allowed:

        raise ValueError(
            f"Unknown modeling partition: {name}"
        )

    file_path = FEATURE_DIR / f"{name}_leads.parquet"

    if not file_path.exists():

        raise FileNotFoundError(file_path)

    data = pd.read_parquet(file_path)

    data["created_at"] = pd.to_datetime(

        data["created_at"]
    )

    data = data.sort_values(

        ["created_at", "lead_id"]

    ).reset_index(drop=True)

    validate_feature_schema(FEATURES)

    if data.empty:

        raise ValueError(
            f"Empty partition: {name}"
        )

    if data["lead_id"].duplicated().any():

        raise ValueError(
            "Duplicate leads detected."
        )

    if not data["split"].eq(name).all():

        raise ValueError(
            "Unexpected partition labels."
        )

    if name != "pending":

        if data[TARGET].isna().any():

            raise ValueError(
                "Missing supervised learning labels."
            )

        if not data[TARGET].isin([0, 1]).all():

            raise ValueError(
                "Invalid classification labels."
            )

    return data


def get_xy(data):

    X = data[FEATURES].copy()

    y = data[TARGET].astype(int).copy()

    return X, y

# Define candidate models

def build_candidates():

    return {

        "dummy": DummyClassifier(

            strategy="prior"
        ),

        "logistic": LogisticRegression(

            max_iter=1000,

            random_state=RANDOM_STATE
        ),

        "balanced_logistic": LogisticRegression(

            max_iter=1000,

            class_weight="balanced",

            random_state=RANDOM_STATE
        ),

        "decision_tree": DecisionTreeClassifier(

            max_depth=4,

            min_samples_leaf=60,

            random_state=RANDOM_STATE
        ),

        "random_forest": RandomForestClassifier(

            n_estimators=120,

            min_samples_leaf=30,

            n_jobs=1,

            random_state=RANDOM_STATE
        ),

        "gradient_boosting_30": GradientBoostingClassifier(

            n_estimators=30,

            max_depth=2,

            random_state=RANDOM_STATE
        ),

        "gradient_boosting_80": GradientBoostingClassifier(

            n_estimators=80,

            max_depth=2,

            random_state=RANDOM_STATE
        ),

        "xgboost": XGBClassifier(

            n_estimators=60,

            max_depth=2,

            learning_rate=0.07,

            n_jobs=1,

            random_state=RANDOM_STATE
        ),

        "lightgbm": LGBMClassifier(

            n_estimators=60,

            num_leaves=5,

            learning_rate=0.05,

            n_jobs=1,

            verbosity=-1,

            random_state=RANDOM_STATE
        )
    }

# Create temporal cross-validation folds

def temporal_folds(data):

    for fold_number, start in enumerate(

        pd.to_datetime(CV_STARTS),

        start=1
    ):

        end = start + pd.DateOffset(months=3)

        label_available = (

            data["created_at"]

            + pd.Timedelta(days=HORIZON_DAYS)
        )

        train_fold = data.loc[

            label_available < start

        ].copy()

        validation_fold = data.loc[

            (data["created_at"] >= start)

            & (data["created_at"] < end)

        ].copy()

        if train_fold.empty or validation_fold.empty:

            raise ValueError(
                f"Empty fold: {fold_number}"
            )

        if train_fold[TARGET].nunique() != 2:

            raise ValueError(
                "Training fold requires both classes."
            )

        if validation_fold[TARGET].nunique() != 2:

            raise ValueError(
                "Validation fold requires both classes."
            )

        overlap = set(

            train_fold["lead_id"]

        ).intersection(

            validation_fold["lead_id"]
        )

        if overlap:

            raise ValueError(
                "Cross-validation identifier overlap."
            )

        yield (

            fold_number,

            train_fold,

            validation_fold
        )

# Build the complete machine learning pipeline

def fit_model(data, estimator):

    X, y = get_xy(data)

    preprocessor = build_preprocessor()

    preprocessor.set_output(

        transform="pandas"
    )

    pipeline = make_pipeline(

        preprocessor,

        clone(estimator)
    )

    pipeline.fit(X, y)

    return pipeline


def predict_probability(pipeline, data):

    probabilities = pipeline.predict_proba(

        data[FEATURES]

    )[:, 1]

    return probabilities

# Cross-validatin and model comparison

def evaluate_candidates(train):

    records = []

    oof_records = []

    for name, estimator in build_candidates().items():

        print(f"\nTraining: {name}")

        for fold, fit_data, holdout in temporal_folds(

            train
        ):

            pipeline = fit_model(

                fit_data,

                estimator
            )

            probabilities = predict_probability(

                pipeline,

                holdout
            )

            actual = holdout[TARGET].astype(int)

            average_precision = average_precision_score(

                actual,

                probabilities
            )

            roc_auc = roc_auc_score(

                actual,

                probabilities
            )

            brier = brier_score_loss(

                actual,

                probabilities
            )

            records.append({

                "model": name,

                "fold": fold,

                "training_records": len(fit_data),

                "validation_records": len(holdout),

                "average_precision": average_precision,

                "roc_auc": roc_auc,

                "brier_score": brier
            })

            predictions = pd.DataFrame({

                "model": name,

                "fold": fold,

                "lead_id": holdout["lead_id"].to_numpy(),

                "actual": actual.to_numpy(),

                "probability": probabilities
            })

            oof_records.append(predictions)

            print(

                f"Fold {fold} | "

                f"AP: {average_precision:.4f} | "

                f"ROC-AUC: {roc_auc:.4f} | "

                f"Brier: {brier:.4f}"
            )

    fold_results = pd.DataFrame(records)

    oof_predictions = pd.concat(

        oof_records,

        ignore_index=True
    )

    return fold_results, oof_predictions

# Rank candidate models

def rank_models(fold_results):

    summary = (

        fold_results.groupby("model")

        .agg(

            folds=("fold", "count"),

            mean_ap=("average_precision", "mean"),

            std_ap=("average_precision", "std"),

            mean_roc_auc=("roc_auc", "mean"),

            mean_brier=("brier_score", "mean")
        )

        .reset_index()
    )

    if not summary["folds"].eq(len(CV_STARTS)).all():

        raise ValueError(
            "Incomplete cross-validation results."
        )

    summary = summary.sort_values(

        ["mean_ap", "mean_brier", "model"],

        ascending=[False, True, True]

    ).reset_index(drop=True)

    summary["rank"] = summary.index + 1

    return summary

# Excecute model training

def main():

    print("=" * 75)

    print("IM CLOUD TECHNOLOGIES")

    print("PREDICTIVE LEAD SCORING MODEL TRAINING")

    print("=" * 75)

    TRAINING_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    MODEL_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    train = load_partition("train")

    print(f"Training leads: {len(train):,}")

    print(

        f"Positive rate: "

        f"{train[TARGET].mean() * 100:.2f}%"
    )

    print(

        f"Model configurations: "

        f"{len(build_candidates())}"
    )

    print(f"Temporal folds: {len(CV_STARTS)}")

    fold_results, oof = evaluate_candidates(train)

    ranking = rank_models(fold_results)

    winner = ranking.iloc[0]["model"]

    if winner == "dummy":

        raise RuntimeError(
            "No candidate outperformed the baseline."
        )

    print("\nMODEL LEADERBOARD")

    print(

        ranking.round(5).to_string(index=False)
    )

    print(f"\nSelected model: {winner}")

    selected = fit_model(

        train,

        build_candidates()[winner]
    )

    selected_oof = oof.loc[

        oof["model"] == winner

    ].copy()

    if selected_oof["lead_id"].duplicated().any():

        raise ValueError(
            "Duplicate OOF observations."
        )

    fold_results.to_csv(

        TRAINING_DIR / "cross_validation_results.csv",

        index=False
    )

    ranking.to_csv(

        TRAINING_DIR / "model_leaderboard.csv",

        index=False
    )

    selected_oof.to_parquet(

        TRAINING_DIR / "selected_model_oof.parquet",

        index=False
    )

    joblib.dump(

        {

            "model_name": winner,

            "pipeline": selected,

            "features": FEATURES
        },

        MODEL_DIR / "lead_candidate.joblib"
    )

    print("\nCross-validation completed.")

    print("Candidate model saved.")

    print("Out-of-fold predictions saved.")

    print("Held-out test data untouched.")

    print("\nMODEL TRAINING COMPLETED")


if __name__ == "__main__":

    main()