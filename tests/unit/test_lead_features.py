import numpy as np
import pandas as pd
import pytest

from src.features.lead_features import (

    FEATURES,

    TARGET,

    analyze_feature_conversion,

    assign_temporal_split,

    build_feature_report,

    build_preprocessor,

    create_partitions,

    summarize_partitions,

    transform_partitions,

    validate_feature_data,

    validate_feature_schema,

    validate_temporal_boundaries
)


@pytest.fixture
def leads():

    return pd.DataFrame({

        "lead_id": list(range(1, 9)),

        "visitor_id": list(range(101, 109)),

        "created_at": pd.to_datetime([

            "2023-05-01",

            "2024-06-01",

            "2024-12-20",

            "2025-02-01",

            "2025-03-01",

            "2025-08-01",

            "2025-09-01",

            "2025-12-20"
        ]),

        "channel": [

            "Google", "Email",

            "Email", "Google",

            "Email", "Google",

            "Email", "Google"
        ],

        "device": [

            "desktop", "mobile"

        ] * 4,

        "service": [

            "AI", "Cloud"

        ] * 4,

        "industry": [

            "Retail", "IT"

        ] * 4,

        "employees": [

            100, 200, 300, 400,

            500, 600, 700, 800
        ],

        "touches_90d": [

            2, 3, 1, 2,

            3, 1, 2, 3
        ],

        "channels_90d": [

            1, 2, 1, 1,

            2, 1, 2, 2
        ],

        "clicks_90d": [

            0, 1, 0, 1,

            1, 0, 1, 1
        ],

        "pricing_views": [

            1, 0, 0, 1,

            0, 1, 0, 1
        ],

        "scrolls": [

            1, 1, 0, 1,

            0, 1, 1, 1
        ],

        TARGET: pd.array(

            [1, 0, 0, 1, 0, 1, 0, None],

            dtype="Int64"
        )
    })


def test_valid_schema():

    assert validate_feature_schema(FEATURES)


def test_target_leakage():

    with pytest.raises(ValueError):

        validate_feature_schema(

            FEATURES + [TARGET]
        )


def test_revenue_leakage():

    with pytest.raises(ValueError):

        validate_feature_schema(

            ["channel", "collected_usd"]
        )


def test_identifier_leakage():

    with pytest.raises(ValueError):

        validate_feature_schema(

            ["device", "lead_id"]
        )


def test_unknown_feature():

    with pytest.raises(ValueError):

        validate_feature_schema(

            ["device", "unknown_value"]
        )


def test_duplicate_feature():

    with pytest.raises(ValueError):

        validate_feature_schema(

            ["channel", "channel"]
        )


def test_empty_feature_list():

    with pytest.raises(ValueError):

        validate_feature_schema([])


def test_valid_data(leads):

    assert validate_feature_data(leads)


def test_empty_dataset(leads):

    with pytest.raises(ValueError):

        validate_feature_data(

            leads.iloc[:0]
        )


def test_duplicate_lead(leads):

    leads.loc[1, "lead_id"] = 1

    with pytest.raises(ValueError):

        validate_feature_data(leads)


def test_duplicate_visitor(leads):

    leads.loc[1, "visitor_id"] = 101

    with pytest.raises(ValueError):

        validate_feature_data(leads)


def test_missing_feature(leads):

    leads = leads.drop(columns="device")

    with pytest.raises(ValueError):

        validate_feature_data(leads)


def test_missing_value(leads):

    leads.loc[0, "channel"] = None

    with pytest.raises(ValueError):

        validate_feature_data(leads)


def test_negative_feature(leads):

    leads.loc[0, "touches_90d"] = -1

    with pytest.raises(ValueError):

        validate_feature_data(leads)


def test_invalid_employee_count(leads):

    leads.loc[0, "employees"] = 0

    with pytest.raises(ValueError):

        validate_feature_data(leads)


def test_invalid_channel_count(leads):

    leads.loc[0, "channels_90d"] = 10

    with pytest.raises(ValueError):

        validate_feature_data(leads)


def test_invalid_click_count(leads):

    leads.loc[0, "clicks_90d"] = 10

    with pytest.raises(ValueError):

        validate_feature_data(leads)


def test_invalid_label(leads):

    leads.loc[0, TARGET] = 2

    with pytest.raises(ValueError):

        validate_feature_data(leads)


def test_missing_mature_label(leads):

    leads.loc[0, TARGET] = pd.NA

    with pytest.raises(ValueError):

        validate_feature_data(leads)


def test_premature_label(leads):

    leads.loc[7, TARGET] = 1

    with pytest.raises(ValueError):

        validate_feature_data(leads)


def test_temporal_split(leads):

    result = assign_temporal_split(

        leads["created_at"]
    )

    assert result.tolist() == [

        "train",

        "train",

        "gap",

        "validation",

        "validation",

        "test",

        "test",

        "pending"
    ]


def test_missing_timestamp():

    dates = pd.Series(

        pd.to_datetime(["2025-01-01", None])
    )

    with pytest.raises(ValueError):

        assign_temporal_split(dates)


def test_partition_reconciliation(leads):

    partitions = create_partitions(leads)

    assert sum(

        len(frame)

        for frame in partitions.values()

    ) == len(leads)


def test_training_partition(leads):

    partitions = create_partitions(leads)

    assert len(partitions["train"]) == 2


def test_validation_partition(leads):

    partitions = create_partitions(leads)

    assert len(partitions["validation"]) == 2


def test_test_partition(leads):

    partitions = create_partitions(leads)

    assert len(partitions["test"]) == 2


def test_pending_partition(leads):

    partitions = create_partitions(leads)

    assert len(partitions["pending"]) == 1

    assert partitions["pending"][TARGET].isna().all()


def test_gap_partition(leads):

    partitions = create_partitions(leads)

    assert len(partitions["gap"]) == 1


def test_temporal_boundaries(leads):

    partitions = create_partitions(leads)

    assert validate_temporal_boundaries(

        partitions
    )


def test_detect_temporal_overlap(leads):

    partitions = create_partitions(leads)

    partitions["train"].loc[

        0, "created_at"

    ] = pd.Timestamp("2025-02-01")

    with pytest.raises(ValueError):

        validate_temporal_boundaries(partitions)


def test_detect_identifier_overlap(leads):

    partitions = create_partitions(leads)

    partitions["test"].loc[

        0, "lead_id"

    ] = 1

    with pytest.raises(ValueError):

        validate_temporal_boundaries(partitions)


def test_preprocessor(leads):

    processor = build_preprocessor()

    result = processor.fit_transform(

        leads[FEATURES]
    )

    assert result.shape[0] == len(leads)

    assert result.shape[1] > len(FEATURES)


def test_unknown_category(leads):

    processor = build_preprocessor()

    processor.fit(

        leads[FEATURES]
    )

    new_data = leads[FEATURES].iloc[[0]].copy()

    new_data["channel"] = "New channel"

    transformed = processor.transform(new_data)

    assert np.isfinite(transformed).all()


def test_transformed_shapes(leads):

    partitions = create_partitions(leads)

    _, transformed = transform_partitions(

        partitions
    )

    assert (

        transformed["train"].shape[1]

        == transformed["validation"].shape[1]

        == transformed["test"].shape[1]
    )


def test_training_standardization(leads):

    partitions = create_partitions(leads)

    _, transformed = transform_partitions(

        partitions
    )

    column = "numerical__employees"

    assert transformed["train"][column].mean() == (

        pytest.approx(0, abs=1e-10)
    )


def test_scaler_fit_only_on_training(leads):

    partitions = create_partitions(leads)

    processor, _ = transform_partitions(

        partitions
    )

    scaler = processor.named_transformers_[

        "numerical"
    ]

    assert scaler.mean_[0] == pytest.approx(150)


def test_feature_quality_report(leads):

    report = build_feature_report(leads)

    assert len(report) == len(FEATURES)

    assert report["missing_values"].sum() == 0


def test_partition_summary(leads):

    partitions = create_partitions(leads)

    result = summarize_partitions(partitions)

    assert len(result) == 5

    assert result["records"].sum() == 8


def test_training_conversion_report(leads):

    partitions = create_partitions(leads)

    result = analyze_feature_conversion(

        partitions["train"]
    )

    device = result.loc[

        result["feature"] == "device"
    ]

    assert device["leads"].sum() == 2

    assert device["conversions"].sum() == 1