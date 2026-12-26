from pathlib import Path

import math

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from src.database.load_postgres import connect


PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORT_DIR = (

    PROJECT_ROOT

    / "reports"

    / "analytics"

    / "attribution"
)

CHART_DIR = REPORT_DIR / "charts"


HALF_LIFE_DAYS = 30

LOOKBACK_DAYS = 365


MODELS = [

    "first_touch",

    "last_touch",

    "linear",

    "time_decay",

    "position_based"
]

# Load attribution paths

def load_paths():

    query = """

        SELECT

            customer_id,

            lead_id,

            visitor_id,

            collected_cents,

            touch_id,

            channel_id,

            channel,

            touch_at,

            lead_created_at,

            kind,

            days_before_lead,

            touch_position,

            touch_count

        FROM analytics.v_attribution_paths

        ORDER BY

            customer_id,

            touch_position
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

    data["touch_at"] = pd.to_datetime(
        data["touch_at"]
    )

    data["lead_created_at"] = pd.to_datetime(
        data["lead_created_at"]
    )

    return data

# Validate attribution paths

def validate_paths(data):

    if data.empty:

        raise ValueError(
            "Attribution dataset is empty."
        )

    required = [

        "customer_id",

        "touch_id",

        "channel",

        "collected_cents",

        "days_before_lead",

        "touch_position",

        "touch_count",

        "touch_at",

        "lead_created_at"
    ]

    if data[required].isna().any().any():

        raise ValueError(
            "Missing values or unmatched customers."
        )

    if data.duplicated(

        ["customer_id", "touch_id"]

    ).any():

        raise ValueError(
            "Duplicate attribution touchpoints."
        )

    if (data["days_before_lead"] <= 0).any():

        raise ValueError(
            "Invalid touchpoint timing."
        )

    if (

        data["days_before_lead"] > LOOKBACK_DAYS

    ).any():

        raise ValueError(
            "Touchpoint outside lookback window."
        )

    if (

        data["touch_at"] >= data["lead_created_at"]

    ).any():

        raise ValueError(
            "Post-lead touchpoint detected."
        )

    if (data["collected_cents"] < 0).any():

        raise ValueError(
            "Negative collected value."
        )

    revenue_counts = (

        data.groupby("customer_id")

        ["collected_cents"]

        .nunique()
    )

    if (revenue_counts != 1).any():

        raise ValueError(
            "Inconsistent customer collections."
        )

    ordered = data.sort_values([

        "customer_id",

        "touch_at",

        "touch_id"
    ])

    expected_positions = (

        ordered.groupby("customer_id")

        .cumcount() + 1
    )

    if not (

        ordered["touch_position"] == expected_positions

    ).all():

        raise ValueError(
            "Incorrect touchpoint ordering."
        )

    expected_counts = (

        data.groupby("customer_id")

        ["touch_id"]

        .transform("size")
    )

    if not (

        data["touch_count"] == expected_counts

    ).all():

        raise ValueError(
            "Incorrect touchpoint count."
        )

    return True

# Calculate attribution weights

def calculate_weights(

    ages,

    half_life=HALF_LIFE_DAYS
):

    ages = list(ages)

    count = len(ages)

    if count == 0:

        raise ValueError(
            "At least one touchpoint is required."
        )

    if half_life <= 0 or not math.isfinite(half_life):

        raise ValueError(
            "Half-life must be positive and finite."
        )

    if any(

        age < 0 or not math.isfinite(age)

        for age in ages

    ):

        raise ValueError(
            "Invalid touchpoint age."
        )

    if ages != sorted(
        ages,
        reverse=True
    ):

        raise ValueError(
            "Touchpoints must be chronological."
        )

    first_touch = [

        1.0 if index == 0 else 0.0

        for index in range(count)
    ]

    last_touch = [

        1.0 if index == count - 1 else 0.0

        for index in range(count)
    ]

    linear = [

        1.0 / count

        for _ in range(count)
    ]

    decay = [

        2 ** (-age / half_life)

        for age in ages
    ]

    decay_total = sum(decay)

    if decay_total == 0:

        raise ValueError(
            "Time-decay weights underflowed."
        )

    time_decay = [

        value / decay_total

        for value in decay
    ]

    if count <= 2:

        position_based = linear.copy()

    else:

        middle_weight = 0.20 / (count - 2)

        position_based = (

            [0.40]

            + [middle_weight] * (count - 2)

            + [0.40]
        )

    return {

        "first_touch": first_touch,

        "last_touch": last_touch,

        "linear": linear,

        "time_decay": time_decay,

        "position_based": position_based
    }

# calculate attribution weights

def calculate_weights(

    ages,

    half_life=HALF_LIFE_DAYS
):

    ages = list(ages)

    count = len(ages)

    if count == 0:

        raise ValueError(
            "At least one touchpoint is required."
        )

    if half_life <= 0 or not math.isfinite(half_life):

        raise ValueError(
            "Half-life must be positive and finite."
        )

    if any(

        age < 0 or not math.isfinite(age)

        for age in ages

    ):

        raise ValueError(
            "Invalid touchpoint age."
        )

    if ages != sorted(
        ages,
        reverse=True
    ):

        raise ValueError(
            "Touchpoints must be chronological."
        )

    first_touch = [

        1.0 if index == 0 else 0.0

        for index in range(count)
    ]

    last_touch = [

        1.0 if index == count - 1 else 0.0

        for index in range(count)
    ]

    linear = [

        1.0 / count

        for _ in range(count)
    ]

    decay = [

        2 ** (-age / half_life)

        for age in ages
    ]

    decay_total = sum(decay)

    if decay_total == 0:

        raise ValueError(
            "Time-decay weights underflowed."
        )

    time_decay = [

        value / decay_total

        for value in decay
    ]

    if count <= 2:

        position_based = linear.copy()

    else:

        middle_weight = 0.20 / (count - 2)

        position_based = (

            [0.40]

            + [middle_weight] * (count - 2)

            + [0.40]
        )

    return {

        "first_touch": first_touch,

        "last_touch": last_touch,

        "linear": linear,

        "time_decay": time_decay,

        "position_based": position_based
    }

# Financial allocation with exact cents

def allocate_cents(total_cents, weights):

    if total_cents < 0:

        raise ValueError(
            "Collected value cannot be negative."
        )

    if not weights:

        raise ValueError(
            "Weights cannot be empty."
        )

    if any(

        weight < 0 or not math.isfinite(weight)

        for weight in weights

    ):

        raise ValueError(
            "Invalid attribution weight."
        )

    if not math.isclose(

        sum(weights),

        1.0,

        abs_tol=1e-9
    ):

        raise ValueError(
            "Weights must sum to one."
        )

    raw_amounts = [

        total_cents * weight

        for weight in weights
    ]

    allocated = [

        int(amount)

        for amount in raw_amounts
    ]

    remaining = total_cents - sum(allocated)

    order = sorted(

        range(len(weights)),

        key=lambda index: (

            raw_amounts[index]

            - allocated[index]
        ),

        reverse=True
    )

    for index in order[:remaining]:

        allocated[index] += 1

    if sum(allocated) != total_cents:

        raise ValueError(
            "Financial allocation failed."
        )

    return allocated

#  Run all five attribution models

def calculate_attribution(data):

    validate_paths(data)

    records = []

    ordered = data.sort_values([

        "customer_id",

        "touch_position"
    ])

    for customer_id, group in ordered.groupby(

        "customer_id",

        sort=False

    ):

        total_cents = int(

            group["collected_cents"].iloc[0]
        )

        ages = group[
            "days_before_lead"
        ].tolist()

        weights = calculate_weights(ages)

        touchpoints = group.to_dict(
            orient="records"
        )

        for model, model_weights in weights.items():

            amounts = allocate_cents(

                total_cents,

                model_weights
            )

            for touch, weight, amount in zip(

                touchpoints,

                model_weights,

                amounts
            ):

                records.append({

                    "customer_id": customer_id,

                    "touch_id": touch["touch_id"],

                    "channel": touch["channel"],

                    "touch_position":
                        touch["touch_position"],

                    "model": model,

                    "weight": weight,

                    "attributed_cents": amount
                })

    result = pd.DataFrame(records)

    result["attributed_usd"] = (

        result["attributed_cents"] / 100
    )

    return result

# Customer-level and model-level reconciliation

def reconcile_attribution(data, attribution):

    expected = (

        data.groupby("customer_id")

        ["collected_cents"]

        .first()

        .sort_index()
    )

    if set(attribution["model"]) != set(MODELS):

        raise ValueError(
            "Missing or unexpected attribution models."
        )

    records = []

    for model in MODELS:

        subset = attribution.loc[

            attribution["model"] == model
        ]

        actual = (

            subset.groupby("customer_id")

            ["attributed_cents"]

            .sum()

            .sort_index()
        )

        if not actual.index.equals(expected.index):

            raise ValueError(
                f"Customer mismatch in {model}."
            )

        if not (actual == expected).all():

            raise ValueError(
                f"Customer reconciliation failed: {model}"
            )

        weights = (

            subset.groupby("customer_id")

            ["weight"]

            .sum()
        )

        if not (

            (weights - 1).abs() < 1e-9

        ).all():

            raise ValueError(
                f"Weight reconciliation failed: {model}"
            )

        expected_total = int(expected.sum())

        actual_total = int(actual.sum())

        records.append({

            "model": model,

            "customers": len(actual),

            "expected_usd": expected_total / 100,

            "attributed_usd": actual_total / 100,

            "difference_usd": (

                actual_total - expected_total

            ) / 100,

            "status": "PASS"
        })

    return pd.DataFrame(records)

# Compare channel attribution models

def compare_models(attribution):

    grouped = (

        attribution.groupby(

            ["channel", "model"]

        )["attributed_cents"]

        .sum()

        .unstack(fill_value=0)
    )

    result = grouped[MODELS].copy() / 100

    result["first_vs_last_usd"] = (

        result["first_touch"]

        - result["last_touch"]
    )

    result["linear_vs_last_usd"] = (

        result["linear"]

        - result["last_touch"]
    )

    result["max_attribution_usd"] = (

        result[MODELS].max(axis=1)
    )

    result["min_attribution_usd"] = (

        result[MODELS].min(axis=1)
    )

    result["model_range_usd"] = (

        result["max_attribution_usd"]

        - result["min_attribution_usd"]
    )

    result["model_range_pct"] = (

        result["model_range_usd"]

        / result["last_touch"].replace(

            0,

            float("nan")

        )

        * 100
    )

    result.columns.name = None

    return (

        result.reset_index()

        .sort_values(

            "linear",

            ascending=False
        )

        .round(2)
    )

# analyse customer path legends

def analyze_path_lengths(data):

    customers = (

        data.groupby("customer_id")

        .agg(

            touch_count=("touch_id", "count"),

            distinct_channels=("channel", "nunique"),

            collected_cents=("collected_cents", "first")
        )

        .reset_index()
    )

    summary = (

        customers.groupby("touch_count")

        .agg(

            customers=("customer_id", "count"),

            avg_distinct_channels=(

                "distinct_channels",

                "mean"
            ),

            collected_cents=(

                "collected_cents",

                "sum"
            )
        )

        .reset_index()
    )

    summary["collected_usd"] = (

        summary["collected_cents"] / 100
    )

    summary["customer_share_pct"] = (

        summary["customers"]

        / summary["customers"].sum()

        * 100
    )

    summary["avg_collections_per_customer"] = (

        summary["collected_usd"]

        / summary["customers"]
    )

    return summary.drop(

        columns="collected_cents"

    ).round(2)

# Chart 1 — Attribution model comparison

def plot_attribution(comparison):

    chart_data = (

        comparison.set_index("channel")[MODELS]

        / 1_000_000
    )

    chart_data.columns = [

        "First Touch",

        "Last Touch",

        "Linear",

        "Time Decay",

        "Position Based"
    ]

    ax = chart_data.plot(

        kind="bar",

        figsize=(16, 8),

        width=0.82,

        color=[

            "#1E3A8A",

            "#2563EB",

            "#0891B2",

            "#0D9488",

            "#D97706"
        ]
    )

    ax.set_title(

        "Marketing Attribution Model Comparison",

        fontsize=16,

        fontweight="bold"
    )

    ax.set_ylabel(

        "Attributed collections (USD millions)"
    )

    ax.set_xlabel("Marketing channel")

    ax.tick_params(

        axis="x",

        rotation=35
    )

    ax.grid(

        axis="y",

        alpha=0.2
    )

    ax.legend(ncol=3)

    fig = ax.get_figure()

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "01_attribution_comparison.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Chart 2 — First-touch versus last-touch

def plot_attribution_difference(comparison):

    data = comparison.sort_values(

        "first_vs_last_usd"
    )

    colors = [

        "#0D9488"

        if value >= 0

        else "#DC2626"

        for value in data["first_vs_last_usd"]
    ]

    fig, ax = plt.subplots(

        figsize=(13, 7)
    )

    bars = ax.barh(

        data["channel"],

        data["first_vs_last_usd"],

        color=colors
    )

    ax.axvline(

        0,

        color="#1E293B",

        linewidth=1
    )

    ax.bar_label(

        bars,

        labels=[

            f"${value:,.0f}"

            for value in data["first_vs_last_usd"]

        ],

        padding=5
    )

    ax.margins(x=0.25)

    ax.set_title(

        "First-Touch Minus Last-Touch Attribution",

        fontsize=15,

        fontweight="bold"
    )

    ax.set_xlabel(

        "Difference in attributed collections (USD)"
    )

    ax.grid(

        axis="x",

        alpha=0.2
    )

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "02_first_vs_last.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Chart 3 — Customer journey length

def plot_path_lengths(summary):

    fig, ax = plt.subplots(

        figsize=(11, 6)
    )

    bars = ax.bar(

        summary["touch_count"].astype(str),

        summary["customers"],

        color="#2563EB"
    )

    ax.bar_label(

        bars,

        padding=4
    )

    ax.set_title(

        "Marketing Touchpoints Before Lead Creation",

        fontsize=15,

        fontweight="bold"
    )

    ax.set_xlabel("Number of eligible touchpoints")

    ax.set_ylabel("Converted customers")

    ax.margins(y=0.15)

    ax.grid(

        axis="y",

        alpha=0.2
    )

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "03_customer_path_lengths.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Main execution pipeline

def main():

    print("=" * 75)

    print("IM CLOUD TECHNOLOGIES")

    print("MULTI-TOUCH MARKETING ATTRIBUTION")

    print("=" * 75)

    REPORT_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    CHART_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    print("\nLoading attribution paths...")

    data = load_paths()

    validate_paths(data)

    print("Attribution path validation: PASS")

    customer_count = data["customer_id"].nunique()

    touch_counts = (

        data.groupby("customer_id")

        ["touch_id"]

        .count()
    )

    channel_counts = (

        data.groupby("customer_id")

        ["channel"]

        .nunique()
    )

    print(f"Customers: {customer_count:,}")

    print(f"Eligible touchpoints: {len(data):,}")

    print(

        f"Single-touch customers: "

        f"{(touch_counts == 1).sum():,}"
    )

    print(

        f"Multi-touch customers: "

        f"{(touch_counts > 1).sum():,}"
    )

    print(

        f"Multi-channel customers: "

        f"{(channel_counts > 1).sum():,}"
    )

    print("\nCalculating attribution models...")

    attribution = calculate_attribution(data)

    reconciliation = reconcile_attribution(

        data,

        attribution
    )

    comparison = compare_models(attribution)

    path_lengths = analyze_path_lengths(data)

    reports = {

        "attribution_detail": attribution,

        "attribution_reconciliation": reconciliation,

        "channel_attribution_comparison": comparison,

        "customer_path_lengths": path_lengths
    }

    for name, frame in reports.items():

        frame.to_csv(

            REPORT_DIR / f"{name}.csv",

            index=False
        )

    plot_attribution(comparison)

    plot_attribution_difference(comparison)

    plot_path_lengths(path_lengths)

    print("\nFINANCIAL RECONCILIATION")

    print(

        reconciliation.to_string(index=False)
    )

    print("\nCHANNEL ATTRIBUTION")

    print(

        comparison[

            ["channel"] + MODELS

        ].to_string(index=False)
    )

    print("\nATTRIBUTION SENSITIVITY")

    print(

        comparison[[

            "channel",

            "first_vs_last_usd",

            "model_range_usd",

            "model_range_pct"

        ]].sort_values(

            "model_range_usd",

            ascending=False

        ).to_string(index=False)
    )

    print("\nCUSTOMER PATH LENGTHS")

    print(

        path_lengths.to_string(index=False)
    )

    print("\nSUMMARY")

    print(

        f"Attribution records: "

        f"{len(attribution):,}"
    )

    print(f"Models: {len(MODELS)}")

    print(f"Reports generated: {len(reports)}")

    print("Charts generated: 3")

    print("Financial reconciliation: PASS")

    print("Report directory:", REPORT_DIR)

    print("\nATTRIBUTION ANALYSIS COMPLETED")


if __name__ == "__main__":

    main()