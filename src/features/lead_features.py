# imports and configuration

from pathlib import Path

import json
import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer

from sklearn.preprocessing import (

    OneHotEncoder,

    StandardScaler
)

from src.database.load_postgres import connect


PROJECT_ROOT = Path(__file__).resolve().parents[2]


FEATURE_DIR = (

    PROJECT_ROOT

    / "data"

    / "processed"

    / "features"

    / "lead_scoring"
)


REPORT_DIR = (

    PROJECT_ROOT

    / "reports"

    / "models"

    / "lead_scoring"
)


MODEL_DIR = (

    PROJECT_ROOT

    / "models"

    / "lead_scoring"
)


TARGET = "won_45d"

HORIZON_DAYS = 45

TRAIN_CUTOFF = pd.Timestamp("2025-01-01")

VALIDATION_CUTOFF = pd.Timestamp("2025-07-01")

OBSERVATION_END = pd.Timestamp("2026-01-01")


CATEGORICAL_FEATURES = [

    "channel",

    "device",

    "service",

    "industry"
]


NUMERICAL_FEATURES = [

    "employees",

    "touches_90d",

    "channels_90d",

    "clicks_90d",

    "pricing_views",

    "scrolls"
]


FEATURES = (

    CATEGORICAL_FEATURES

    + NUMERICAL_FEATURES
)


IDENTIFIERS = [

    "lead_id",

    "visitor_id",

    "created_at"
]


FORBIDDEN_FEATURES = {

    "lead_id",

    "visitor_id",

    "created_at",

    "customer_id",

    "customer_since",

    "opportunity_id",

    "opportunity_status",

    "subscription_id",

    "collected_usd",

    "invoiced_usd",

    "cancelled_at",

    "days_to_customer",

    "won_45d",

    "split"
}

# Load the feature dataset

def load_features():

    query = """

        SELECT *

        FROM analytics.v_lead_features

        ORDER BY created_at, lead_id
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

    data["created_at"] = pd.to_datetime(

        data["created_at"]
    )

    data[TARGET] = data[TARGET].astype("Int64")

    return data

# Validate feature definitions

def validate_feature_schema(features):

    if not features:

        raise ValueError(
            "Feature list cannot be empty."
        )

    if len(features) != len(set(features)):

        raise ValueError(
            "Duplicate feature names."
        )

    leaked = set(features).intersection(

        FORBIDDEN_FEATURES
    )

    if leaked:

        raise ValueError(

            f"Forbidden features detected: "

            f"{sorted(leaked)}"
        )

    unknown = set(features).difference(

        FEATURES
    )

    if unknown:

        raise ValueError(

            f"Unapproved features detected: "

            f"{sorted(unknown)}"
        )

    return True

# Dataset integrity checks

def validate_feature_data(data):

    if data.empty:

        raise ValueError(
            "Feature dataset is empty."
        )

    validate_feature_schema(FEATURES)

    required = (

        IDENTIFIERS

        + FEATURES

        + [TARGET]
    )

    missing = set(required).difference(

        data.columns
    )

    if missing:

        raise ValueError(

            f"Missing feature columns: "

            f"{sorted(missing)}"
        )

    if data[IDENTIFIERS].isna().any().any():

        raise ValueError(
            "Missing lead identifiers."
        )

    if data["lead_id"].duplicated().any():

        raise ValueError(
            "Duplicate lead records."
        )

    if data["visitor_id"].duplicated().any():

        raise ValueError(
            "Multiple leads per visitor detected."
        )

    if data[FEATURES].isna().any().any():

        raise ValueError(
            "Missing feature values."
        )

    numeric = data[NUMERICAL_FEATURES]

    if not np.isfinite(

        numeric.to_numpy(dtype=float)

    ).all():

        raise ValueError(
            "Non-finite numeric features."
        )

    if (numeric < 0).any().any():

        raise ValueError(
            "Negative feature values."
        )

    if (data["employees"] <= 0).any():

        raise ValueError(
            "Invalid employee count."
        )

    if (

        data["channels_90d"]

        > data["touches_90d"]

    ).any():

        raise ValueError(
            "Distinct channels exceed interactions."
        )

    if (

        data["clicks_90d"]

        > data["touches_90d"]

    ).any():

        raise ValueError(
            "Clicks exceed interactions."
        )

    if not data[TARGET].dropna().isin(

        [0, 1]

    ).all():

        raise ValueError(
            "Target must be binary."
        )

    if (data["created_at"] >= OBSERVATION_END).any():

        raise ValueError(
            "Lead created outside observation period."
        )

    label_end = (

        data["created_at"]

        + pd.Timedelta(days=HORIZON_DAYS)
    )

    pending = label_end >= OBSERVATION_END

    if not (

        data[TARGET].isna() == pending

    ).all():

        raise ValueError(
            "Target maturity mismatch."
        )

    return True

# Assign partitions

def assign_temporal_split(created_at):

    if created_at.isna().any():

        raise ValueError(
            "Missing prediction timestamps."
        )

    label_end = (

        created_at

        + pd.Timedelta(days=HORIZON_DAYS)
    )

    split = pd.Series(

        "gap",

        index=created_at.index
    )

    split.loc[

        label_end < TRAIN_CUTOFF

    ] = "train"

    split.loc[

        (created_at >= TRAIN_CUTOFF)

        & (label_end < VALIDATION_CUTOFF)

    ] = "validation"

    split.loc[

        (created_at >= VALIDATION_CUTOFF)

        & (label_end < OBSERVATION_END)

    ] = "test"

    split.loc[

        label_end >= OBSERVATION_END

    ] = "pending"

    return split

# Create and validate partitions

def create_partitions(data):

    validate_feature_data(data)

    result = data.copy()

    result = result.sort_values(

        ["created_at", "lead_id"]

    ).reset_index(drop=True)

    result["split"] = assign_temporal_split(

        result["created_at"]
    )

    partitions = {}

    for name in [

        "train",

        "validation",

        "test",

        "gap",

        "pending"
    ]:

        partitions[name] = (

            result.loc[

                result["split"] == name

            ]

            .copy()

            .reset_index(drop=True)
        )

    for name in ["train", "validation", "test"]:

        frame = partitions[name]

        if frame.empty:

            raise ValueError(
                f"Empty modeling partition: {name}"
            )

        if frame[TARGET].isna().any():

            raise ValueError(
                f"Missing labels in {name}."
            )

        if frame[TARGET].nunique() != 2:

            raise ValueError(
                f"Both classes required in {name}."
            )

    if sum(

        len(frame)

        for frame in partitions.values()

    ) != len(data):

        raise ValueError(
            "Partition reconciliation failed."
        )

    return partitions

# Temporal leakage audit

def validate_temporal_boundaries(partitions):

    names = [

        "train",

        "validation",

        "test"
    ]

    for earlier, later in zip(

        names,

        names[1:]
    ):

        left = partitions[earlier]

        right = partitions[later]

        latest_label = (

            left["created_at"].max()

            + pd.Timedelta(days=HORIZON_DAYS)
        )

        earliest_prediction = (

            right["created_at"].min()
        )

        if latest_label >= earliest_prediction:

            raise ValueError(

                f"Temporal overlap between "

                f"{earlier} and {later}."
            )

    combined = pd.concat(

        [

            partitions[name]

            for name in names
        ],

        ignore_index=True
    )

    if combined["lead_id"].duplicated().any():

        raise ValueError(
            "Lead overlap across modeling partitions."
        )

    if combined["visitor_id"].duplicated().any():

        raise ValueError(
            "Visitor overlap across modeling partitions."
        )

    latest_test_label = (

        partitions["test"]["created_at"].max()

        + pd.Timedelta(days=HORIZON_DAYS)
    )

    if latest_test_label >= OBSERVATION_END:

        raise ValueError(
            "Incomplete test observation window."
        )

    return True

# Build preprocessing pipeline

def build_preprocessor():

    categorical_transformer = OneHotEncoder(

        handle_unknown="ignore",

        sparse_output=False
    )

    numerical_transformer = StandardScaler()

    return ColumnTransformer(

        transformers=[

            (

                "categorical",

                categorical_transformer,

                CATEGORICAL_FEATURES
            ),

            (

                "numerical",

                numerical_transformer,

                NUMERICAL_FEATURES
            )
        ],

        remainder="drop",

        verbose_feature_names_out=True
    )

# Fit preprocessing on training data

def transform_partitions(partitions):

    preprocessor = build_preprocessor()

    train_features = partitions["train"][FEATURES]

    preprocessor.fit(train_features)

    transformed = {}

    feature_names = (

        preprocessor.get_feature_names_out()
    )

    for name in [

        "train",

        "validation",

        "test",

        "pending"
    ]:

        frame = partitions[name]

        if frame.empty:

            transformed[name] = pd.DataFrame(

                columns=feature_names
            )

            continue

        values = preprocessor.transform(

            frame[FEATURES]
        )

        if not np.isfinite(values).all():

            raise ValueError(

                f"Invalid transformed values in {name}."
            )

        transformed[name] = pd.DataFrame(

            values,

            columns=feature_names,

            index=frame.index
        )

    return preprocessor, transformed

# Create partition summaries

def summarize_partitions(partitions):

    rows = []

    for name, frame in partitions.items():

        known = frame[TARGET].dropna()

        positive = int(

            known.eq(1).sum()
        )

        negative = int(

            known.eq(0).sum()
        )

        conversion = (

            positive / len(known) * 100

            if len(known) > 0

            else float("nan")
        )

        rows.append({

            "partition": name,

            "records": len(frame),

            "known_labels": len(known),

            "positive_labels": positive,

            "negative_labels": negative,

            "missing_labels": int(

                frame[TARGET].isna().sum()
            ),

            "conversion_pct": conversion,

            "first_prediction": frame[

                "created_at"

            ].min(),

            "last_prediction": frame[

                "created_at"

            ].max()
        })

    return pd.DataFrame(rows)

# Feature quality report

def build_feature_report(train):

    rows = []

    for feature in FEATURES:

        series = train[feature]

        numerical = feature in NUMERICAL_FEATURES

        rows.append({

            "feature": feature,

            "feature_type": (

                "Numerical"

                if numerical

                else "Categorical"
            ),

            "data_type": str(series.dtype),

            "records": len(series),

            "missing_values": int(

                series.isna().sum()
            ),

            "unique_values": int(

                series.nunique()
            ),

            "constant_feature": (

                series.nunique() <= 1
            ),

            "minimum": (

                series.min()

                if numerical

                else None
            ),

            "maximum": (

                series.max()

                if numerical

                else None
            ),

            "mean": (

                series.mean()

                if numerical

                else None
            ),

            "standard_deviation": (

                series.std()

                if numerical

                else None
            )
        })

    return pd.DataFrame(rows)

# Training feature convertion analysis

def analyze_feature_conversion(train):

    reports = []

    selected = [

        "channel",

        "device",

        "service",

        "industry",

        "pricing_views",

        "scrolls"
    ]

    for feature in selected:

        summary = (

            train.groupby(

                feature,

                dropna=False
            )

            .agg(

                leads=("lead_id", "size"),

                conversions=(TARGET, "sum"),

                conversion_rate=(TARGET, "mean")
            )

            .reset_index()
        )

        summary = summary.rename(

            columns={feature: "feature_value"}
        )

        summary["feature"] = feature

        summary["feature_value"] = (

            summary["feature_value"].astype(str)
        )

        summary["conversion_pct"] = (

            summary["conversion_rate"] * 100
        )

        reports.append(

            summary[[

                "feature",

                "feature_value",

                "leads",

                "conversions",

                "conversion_pct"
            ]]
        )

    return pd.concat(

        reports,

        ignore_index=True
    )

# Save machine learning datasets and artifacts

def save_artifacts(

    partitions,

    transformed,

    preprocessor
):

    FEATURE_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    MODEL_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    REPORT_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    for name, frame in partitions.items():

        frame.to_parquet(

            FEATURE_DIR / f"{name}_leads.parquet",

            index=False
        )

    for name, frame in transformed.items():

        frame.to_parquet(

            FEATURE_DIR / f"X_{name}.parquet",

            index=False
        )

    for name in [

        "train",

        "validation",

        "test"
    ]:

        labels = partitions[name][[

            "lead_id",

            TARGET
        ]].copy()

        labels.to_parquet(

            FEATURE_DIR / f"y_{name}.parquet",

            index=False
        )

    joblib.dump(

        preprocessor,

        MODEL_DIR / "lead_preprocessor.joblib"
    )

    metadata = {

        "target": TARGET,

        "prediction_horizon_days": HORIZON_DAYS,

        "marketing_lookback_days": 90,

        "training_cutoff": TRAIN_CUTOFF.isoformat(),

        "validation_cutoff": VALIDATION_CUTOFF.isoformat(),

        "observation_end": OBSERVATION_END.isoformat(),

        "categorical_features": CATEGORICAL_FEATURES,

        "numerical_features": NUMERICAL_FEATURES,

        "raw_feature_count": len(FEATURES),

        "transformed_feature_count": len(

            preprocessor.get_feature_names_out()
        ),

        "transformed_features": (

            preprocessor.get_feature_names_out().tolist()
        ),

        "partition_counts": {

            name: len(frame)

            for name, frame in partitions.items()
        }
    }

    metadata_path = (

        MODEL_DIR / "feature_metadata.json"
    )

    with metadata_path.open(

        "w",

        encoding="utf-8"

    ) as file:

        json.dump(

            metadata,

            file,

            indent=4
        )


# Main execution pipeline

def main():

    print("=" * 75)

    print("IM CLOUD TECHNOLOGIES")

    print("LEAD SCORING FEATURE ENGINEERING")

    print("=" * 75)

    print("\nLoading PostgreSQL lead features...")

    data = load_features()

    print(f"Source leads: {len(data):,}")

    validate_feature_data(data)

    print("Feature data validation: PASS")

    print("Feature allowlist validation: PASS")

    partitions = create_partitions(data)

    validate_temporal_boundaries(partitions)

    print("Temporal leakage validation: PASS")

    print("Identifier overlap validation: PASS")

    print("\nFitting training preprocessor...")

    preprocessor, transformed = transform_partitions(

        partitions
    )

    print("Preprocessing completed.")

    summary = summarize_partitions(partitions)

    feature_report = build_feature_report(

        partitions["train"]
    )

    conversion_report = analyze_feature_conversion(

        partitions["train"]
    )

    save_artifacts(

        partitions,

        transformed,

        preprocessor
    )

    reports = {

        "partition_summary": summary,

        "feature_quality": feature_report,

        "training_feature_conversion": conversion_report
    }

    for name, frame in reports.items():

        frame.to_csv(

            REPORT_DIR / f"{name}.csv",

            index=False,

            float_format="%.6f"
        )

    print("\nTEMPORAL PARTITIONS")

    print(

        summary[[

            "partition",

            "records",

            "positive_labels",

            "negative_labels",

            "missing_labels",

            "conversion_pct"

        ]].round({

            "conversion_pct": 2

        }).to_string(index=False)
    )

    print("\nFEATURE QUALITY")

    print(

        feature_report[[

            "feature",

            "feature_type",

            "missing_values",

            "unique_values",

            "constant_feature"

        ]].to_string(index=False)
    )

    print("\nTRANSFORMED DATASETS")

    for name, frame in transformed.items():

        print(

            f"{name:<15}"

            f"Rows: {frame.shape[0]:>7,}"

            f"   Features: {frame.shape[1]:>4}"
        )

    print("\nTRAINING DEVICE PERFORMANCE")

    print(

        conversion_report.loc[

            conversion_report["feature"] == "device"

        ].round({

            "conversion_pct": 2

        }).to_string(index=False)
    )

    print("\nTRAINING PRICING ENGAGEMENT")

    print(

        conversion_report.loc[

            conversion_report["feature"] == "pricing_views"

        ].round({

            "conversion_pct": 2

        }).to_string(index=False)
    )

    print("\nSUMMARY")

    print(f"Raw features: {len(FEATURES)}")

    print(

        f"Categorical features: "

        f"{len(CATEGORICAL_FEATURES)}"
    )

    print(

        f"Numerical features: "

        f"{len(NUMERICAL_FEATURES)}"
    )

    print(

        f"Transformed features: "

        f"{transformed['train'].shape[1]}"
    )

    print(

        f"Modeling records: "

        f"{sum(len(partitions[name]) for name in ['train', 'validation', 'test']):,}"
    )

    print(

        f"Pending predictions: "

        f"{len(partitions['pending']):,}"
    )

    print("Preprocessor saved.")

    print("Feature metadata saved.")

    print("Feature directory:", FEATURE_DIR)

    print("\nFEATURE ENGINEERING COMPLETED")


if __name__ == "__main__":

    main()