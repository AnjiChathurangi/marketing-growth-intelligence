# Imports and configuration

from pathlib import Path

import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from scipy.optimize import linprog

from src.analytics.exploratory_analysis import (

    load_datasets
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORT_DIR = (

    PROJECT_ROOT

    / "reports"

    / "analytics"

    / "optimization"
)

CHART_DIR = REPORT_DIR / "charts"


BASELINE_START = pd.Timestamp("2025-10-01")

BASELINE_END = pd.Timestamp("2025-12-01")

MAX_CHANGE = 0.10

# Prepare the optimization dataset

def prepare_budget_data(channel_month, channels):

    quarter = channel_month.loc[

        channel_month["month"].between(

            BASELINE_START,

            BASELINE_END
        )

    ].copy()

    if quarter.empty:

        raise ValueError(
            "Missing baseline quarter."
        )

    if quarter.duplicated(

        ["channel_id", "month"]

    ).any():

        raise ValueError(
            "Duplicate channel-month records."
        )

    coverage = quarter.groupby(

        "channel_id"

    )["month"].nunique()

    if not coverage.eq(3).all():

        raise ValueError(
            "Incomplete channel quarter."
        )

    baseline = (

        quarter.groupby("channel_id")

        ["spend_usd"]

        .sum()

        .rename("baseline_usd")

        .reset_index()
    )

    result = channels[[

        "channel_id",

        "channel",

        "spend_usd",

        "leads",

        "customers"

    ]].merge(

        baseline,

        on="channel_id",

        how="left",

        validate="one_to_one"
    )

    result = result.sort_values(

        "channel"

    ).reset_index(drop=True)

    if result.isna().any().any():

        raise ValueError(
            "Missing budget optimization data."
        )

    numeric = [

        "spend_usd",

        "baseline_usd",

        "leads",

        "customers"
    ]

    if (result[numeric] < 0).any().any():

        raise ValueError(
            "Negative marketing values."
        )

    result["leads_per_usd"] = (

        result["leads"]

        / result["spend_usd"].replace(

            0,

            float("nan")
        )

    ).fillna(0)

    result["customers_per_usd"] = (

        result["customers"]

        / result["spend_usd"].replace(

            0,

            float("nan")
        )

    ).fillna(0)

    return result

# Linear programming optimization

def optimize_budget(data, max_change=MAX_CHANGE):

    if not 0 <= max_change <= 1:

        raise ValueError(
            "Maximum adjustment must be between 0 and 1."
        )

    if data.empty:

        raise ValueError(
            "Optimization dataset is empty."
        )

    result = data.copy()

    required = [

        "baseline_usd",

        "leads_per_usd",

        "customers_per_usd"
    ]

    values = result[required].to_numpy(

        dtype=float
    )

    if not np.isfinite(values).all():

        raise ValueError(
            "Invalid optimization values."
        )

    if (values < 0).any():

        raise ValueError(
            "Negative optimization values."
        )

    baseline = np.rint(

        result["baseline_usd"].to_numpy()

        * 100

    ).astype("int64")

    lead_rate = result[

        "leads_per_usd"

    ].to_numpy(dtype=float)

    customer_rate = result[

        "customers_per_usd"

    ].to_numpy(dtype=float)

    adjustment = np.floor(

        baseline * max_change + 1e-8

    ).astype("int64")

    lower = baseline - adjustment

    upper = baseline + adjustment

    bounds = list(

        zip(lower, upper)
    )

    solution = linprog(

        c=-lead_rate,

        A_ub=[-customer_rate],

        b_ub=[

            -customer_rate @ baseline
        ],

        A_eq=[

            np.ones(len(baseline))
        ],

        b_eq=[

            baseline.sum()
        ],

        bounds=bounds,

        method="highs",

        integrality=np.ones(

            len(baseline),

            dtype=int
        )
    )

    if not solution.success:

        raise RuntimeError(

            f"Budget optimization failed: "

            f"{solution.message}"
        )

    proposed = np.rint(

        solution.x

    ).astype("int64")

    if proposed.sum() != baseline.sum():

        raise ValueError(
            "Budget reconciliation failed."
        )

    if ((proposed < lower) | (proposed > upper)).any():

        raise ValueError(
            "Channel adjustment limits violated."
        )

    if (

        customer_rate @ proposed

        < customer_rate @ baseline - 1e-6
    ):

        raise ValueError(
            "Customer acquisition guardrail violated."
        )

    result["baseline_usd"] = baseline / 100

    result["proposed_usd"] = proposed / 100

    result["change_usd"] = (

        proposed - baseline

    ) / 100

    result["change_pct"] = (

        result["change_usd"]

        / result["baseline_usd"].replace(

            0,

            float("nan")
        )

        * 100

    ).fillna(0)

    result["estimated_lead_change"] = (

        result["change_usd"]

        * result["leads_per_usd"]
    )

    result["estimated_customer_change"] = (

        result["change_usd"]

        * result["customers_per_usd"]
    )

    result["recommendation"] = "Maintain"

    result.loc[

        result["change_usd"] > 0,

        "recommendation"

    ] = "Increase"

    result.loc[

        result["change_usd"] < 0,

        "recommendation"

    ] = "Decrease"

    return result

# Budget sensitivity analysis

def compare_budget_scenarios(

    data,

    adjustments=(0.00, 0.05, 0.10, 0.15, 0.20)
):

    rows = []

    for limit in adjustments:

        result = optimize_budget(

            data,

            max_change=limit
        )

        rows.append({

            "max_adjustment_pct": limit * 100,

            "baseline_budget_usd": (

                result["baseline_usd"].sum()
            ),

            "proposed_budget_usd": (

                result["proposed_usd"].sum()
            ),

            "reallocated_usd": (

                result["change_usd"].clip(

                    lower=0

                ).sum()
            ),

            "estimated_lead_change": (

                result["estimated_lead_change"].sum()
            ),

            "estimated_customer_change": (

                result["estimated_customer_change"].sum()
            )
        })

    return pd.DataFrame(rows)

# Optimization visualization

def plot_budget_changes(result):

    data = result.sort_values(

        "change_usd"
    )

    colors = [

        "#0D9488"

        if value > 0

        else "#DC2626"

        if value < 0

        else "#64748B"

        for value in data["change_usd"]
    ]

    fig, ax = plt.subplots(

        figsize=(13, 7)
    )

    bars = ax.barh(

        data["channel"],

        data["change_usd"],

        color=colors
    )

    ax.bar_label(

        bars,

        labels=[

            f"${value:,.2f}"

            for value in data["change_usd"]
        ],

        padding=5
    )

    ax.axvline(

        0,

        color="#1E293B",

        linewidth=1
    )

    ax.margins(x=0.25)

    ax.set_title(

        "Proposed Quarterly Marketing Budget Reallocation",

        fontsize=16,

        fontweight="bold"
    )

    ax.set_xlabel("Proposed budget change (USD)")

    ax.grid(axis="x", alpha=0.2)

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "01_budget_reallocation.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Optimization execution

def main():

    print("=" * 75)

    print("IM CLOUD TECHNOLOGIES")

    print("MARKETING BUDGET OPTIMIZATION")

    print("=" * 75)

    CHART_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    datasets = load_datasets()

    data = prepare_budget_data(

        datasets["channel_month"],

        datasets["channels"]
    )

    allocation = optimize_budget(data)

    scenarios = compare_budget_scenarios(data)

    allocation.to_csv(

        REPORT_DIR / "channel_budget_allocation.csv",

        index=False,

        float_format="%.8f"
    )

    scenarios.to_csv(

        REPORT_DIR / "budget_scenarios.csv",

        index=False,

        float_format="%.8f"
    )

    plot_budget_changes(allocation)

    print("\nCHANNEL BUDGET RECOMMENDATIONS")

    print(

        allocation[[

            "channel",

            "baseline_usd",

            "proposed_usd",

            "change_usd",

            "estimated_lead_change",

            "recommendation"

        ]].round(2).to_string(index=False)
    )

    print("\nSENSITIVITY ANALYSIS")

    print(

        scenarios.round(2).to_string(index=False)
    )

    total = allocation["baseline_usd"].sum()

    proposed = allocation["proposed_usd"].sum()

    moved = allocation["change_usd"].clip(

        lower=0

    ).sum()

    additional_leads = allocation[

        "estimated_lead_change"

    ].sum()

    additional_customers = allocation[

        "estimated_customer_change"

    ].sum()

    print("\nSUMMARY")

    print(f"Baseline budget: ${total:,.2f}")

    print(f"Proposed budget: ${proposed:,.2f}")

    print(f"Reallocated budget: ${moved:,.2f}")

    print(

        f"Estimated lead change: "

        f"{additional_leads:,.2f}"
    )

    print(

        f"Estimated customer change: "

        f"{additional_customers:,.2f}"
    )

    print("Budget reconciliation: PASS")

    print("Customer guardrail: PASS")

    print("\nBUDGET OPTIMIZATION COMPLETED")


if __name__ == "__main__":

    main()
    