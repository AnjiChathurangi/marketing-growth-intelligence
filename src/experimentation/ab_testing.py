# imports and configuration

from pathlib import Path

from math import sqrt, erfc, ceil

from statistics import NormalDist

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from src.database.load_postgres import connect


PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORT_DIR = (

    PROJECT_ROOT

    / "reports"

    / "experiments"
)

CHART_DIR = REPORT_DIR / "charts"


ALPHA = 0.05

POWER = 0.80

MINIMUM_UPLIFT_PP = 1.0

PROJECTED_VISITORS = 10_000

# Load experiment results

def load_experiments():

    query = """

        SELECT *

        FROM analytics.v_experiment_metrics

        ORDER BY experiment_id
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

    return data

# Validate experimental data

def validate_experiments(data):

    if data.empty:

        raise ValueError(
            "Experiment dataset is empty."
        )

    if data["experiment_id"].duplicated().any():

        raise ValueError(
            "Duplicate experiment identifiers."
        )

    required = [

        "experiment_id",

        "experiment_name",

        "control_visitors",

        "treatment_visitors",

        "control_clicks",

        "treatment_clicks",

        "total_assignments",

        "unique_visitors",

        "assignment_validation"
    ]

    if data[required].isna().any().any():

        raise ValueError(
            "Missing experiment values."
        )

    if not data["assignment_validation"].eq(

        "PASS"

    ).all():

        raise ValueError(
            "Experiment assignment validation failed."
        )

    if not (

        data["total_assignments"]

        == data["unique_visitors"]

    ).all():

        raise ValueError(
            "Repeated visitor assignments detected."
        )

    if not (

        data["control_visitors"]

        + data["treatment_visitors"]

        == data["total_assignments"]

    ).all():

        raise ValueError(
            "Assignment reconciliation failed."
        )

    for group in ["control", "treatment"]:

        visitors = data[f"{group}_visitors"]

        clicks = data[f"{group}_clicks"]

        if (visitors <= 0).any():

            raise ValueError(
                f"Invalid {group} visitor count."
            )

        if (clicks < 0).any():

            raise ValueError(
                f"Negative {group} clicks."
            )

        if (clicks > visitors).any():

            raise ValueError(
                f"{group} clicks exceed visitors."
            )

    return True

# Statistical test function

def two_proportion_z_test(

    control_clicks,

    control_visitors,

    treatment_clicks,

    treatment_visitors
):

    if min(

        control_visitors,

        treatment_visitors

    ) <= 0:

        raise ValueError(
            "Visitor counts must be positive."
        )

    if not 0 <= control_clicks <= control_visitors:

        raise ValueError(
            "Invalid control clicks."
        )

    if not 0 <= treatment_clicks <= treatment_visitors:

        raise ValueError(
            "Invalid treatment clicks."
        )

    control_rate = (

        control_clicks / control_visitors
    )

    treatment_rate = (

        treatment_clicks / treatment_visitors
    )

    pooled_rate = (

        control_clicks + treatment_clicks

    ) / (

        control_visitors + treatment_visitors
    )

    difference = treatment_rate - control_rate

    standard_error = sqrt(

        pooled_rate

        * (1 - pooled_rate)

        * (

            1 / control_visitors

            + 1 / treatment_visitors
        )
    )

    if standard_error == 0:

        return 0.0, 1.0

    z_statistic = difference / standard_error

    p_value = erfc(

        abs(z_statistic) / sqrt(2)
    )

    return z_statistic, p_value

# Confidence interval function

def confidence_interval(

    control_rate,

    control_visitors,

    treatment_rate,

    treatment_visitors,

    alpha=ALPHA
):

    if not 0 < alpha < 1:

        raise ValueError(
            "Alpha must be between zero and one."
        )

    if min(

        control_visitors,

        treatment_visitors

    ) <= 0:

        raise ValueError(
            "Visitor counts must be positive."
        )

    if not 0 <= control_rate <= 1:

        raise ValueError(
            "Invalid control rate."
        )

    if not 0 <= treatment_rate <= 1:

        raise ValueError(
            "Invalid treatment rate."
        )

    critical_value = NormalDist().inv_cdf(

        1 - alpha / 2
    )

    difference = treatment_rate - control_rate

    standard_error = sqrt(

        control_rate

        * (1 - control_rate)

        / control_visitors

        +

        treatment_rate

        * (1 - treatment_rate)

        / treatment_visitors
    )

    margin = critical_value * standard_error

    lower = difference - margin

    upper = difference + margin

    return lower * 100, upper * 100

# Holm correction

def holm_correction(p_values):

    values = list(p_values)

    if not values:

        raise ValueError(
            "P-values cannot be empty."
        )

    if any(

        not 0 <= value <= 1

        for value in values
    ):

        raise ValueError(
            "Invalid p-value."
        )

    number_of_tests = len(values)

    adjusted = [0.0] * number_of_tests

    ordered_indices = sorted(

        range(number_of_tests),

        key=values.__getitem__
    )

    previous = 0.0

    for rank, index in enumerate(ordered_indices):

        multiplier = number_of_tests - rank

        corrected = values[index] * multiplier

        previous = max(

            previous,

            corrected
        )

        adjusted[index] = min(

            previous,

            1.0
        )

    return adjusted

# sample size calculation

def required_sample_size(

    baseline_rate,

    target_rate,

    alpha=ALPHA,

    power=POWER
):

    if not 0 < baseline_rate < 1:

        raise ValueError(
            "Invalid baseline conversion rate."
        )

    if not 0 < target_rate < 1:

        raise ValueError(
            "Invalid target conversion rate."
        )

    if baseline_rate == target_rate:

        raise ValueError(
            "Target and baseline must differ."
        )

    if not 0 < alpha < 1:

        raise ValueError(
            "Invalid alpha."
        )

    if not 0.5 < power < 1:

        raise ValueError(
            "Planning power must exceed 50%."
        )

    distribution = NormalDist()

    z_alpha = distribution.inv_cdf(

        1 - alpha / 2
    )

    z_power = distribution.inv_cdf(power)

    average_rate = (

        baseline_rate + target_rate

    ) / 2

    first_term = z_alpha * sqrt(

        2

        * average_rate

        * (1 - average_rate)
    )

    second_term = z_power * sqrt(

        baseline_rate

        * (1 - baseline_rate)

        +

        target_rate

        * (1 - target_rate)
    )

    effect = abs(

        target_rate - baseline_rate
    )

    required = (

        (first_term + second_term)

        / effect

    ) ** 2

    return ceil(required)

# Design engine

def recommend_action(

    adjusted_p_value,

    uplift_pp,

    alpha=ALPHA,

    minimum_uplift_pp=MINIMUM_UPLIFT_PP
):

    if not 0 <= adjusted_p_value <= 1:

        raise ValueError(
            "Invalid adjusted p-value."
        )

    if adjusted_p_value >= alpha:

        return "Inconclusive"

    if uplift_pp < 0:

        return "Retain control"

    if uplift_pp >= minimum_uplift_pp:

        return "Rollout candidate"

    return "Review business value"

# Main statistical analysis

def analyze_experiments(data):

    validate_experiments(data)

    rows = []

    for row in data.itertuples(index=False):

        control_n = int(row.control_visitors)

        treatment_n = int(row.treatment_visitors)

        control_clicks = int(row.control_clicks)

        treatment_clicks = int(row.treatment_clicks)

        control_rate = control_clicks / control_n

        treatment_rate = treatment_clicks / treatment_n

        uplift_pp = (

            treatment_rate - control_rate

        ) * 100

        relative_uplift = (

            (treatment_rate - control_rate)

            / control_rate

            * 100

            if control_rate > 0

            else float("nan")
        )

        minimum_cell_count = min(

            control_clicks,

            control_n - control_clicks,

            treatment_clicks,

            treatment_n - treatment_clicks
        )

        if minimum_cell_count < 10:

            raise ValueError(

                f"Insufficient observations for "

                f"normal approximation in "

                f"{row.experiment_name}"
            )

        z_statistic, p_value = two_proportion_z_test(

            control_clicks,

            control_n,

            treatment_clicks,

            treatment_n
        )

        ci_lower, ci_upper = confidence_interval(

            control_rate,

            control_n,

            treatment_rate,

            treatment_n
        )

        rows.append({

            "experiment_id": row.experiment_id,

            "experiment_name": row.experiment_name,

            "control_visitors": control_n,

            "treatment_visitors": treatment_n,

            "control_clicks": control_clicks,

            "treatment_clicks": treatment_clicks,

            "control_rate_pct": control_rate * 100,

            "treatment_rate_pct": treatment_rate * 100,

            "absolute_uplift_pp": uplift_pp,

            "relative_uplift_pct": relative_uplift,

            "z_statistic": z_statistic,

            "p_value": p_value,

            "ci_lower_pp": ci_lower,

            "ci_upper_pp": ci_upper
        })

    result = pd.DataFrame(rows)

    result["adjusted_p_value"] = holm_correction(

        result["p_value"].tolist()
    )

    result["raw_significant"] = (

        result["p_value"] < ALPHA
    )

    result["adjusted_significant"] = (

        result["adjusted_p_value"] < ALPHA
    )

    result["meets_business_threshold"] = (

        result["absolute_uplift_pp"]

        >= MINIMUM_UPLIFT_PP
    )

    result["recommendation"] = [

        recommend_action(

            adjusted_p,

            uplift
        )

        for adjusted_p, uplift in zip(

            result["adjusted_p_value"],

            result["absolute_uplift_pp"]
        )
    ]

    return result.sort_values(

        "adjusted_p_value"
    ).reset_index(drop=True)

# Project additional demo clicks

def simulate_business_impact(

    results,

    projected_visitors=PROJECTED_VISITORS
):

    if projected_visitors <= 0:

        raise ValueError(
            "Projected visitors must be positive."
        )

    impact = results[[

        "experiment_id",

        "experiment_name",

        "control_rate_pct",

        "treatment_rate_pct",

        "absolute_uplift_pp",

        "ci_lower_pp",

        "ci_upper_pp",

        "recommendation"

    ]].copy()

    impact["projected_visitors"] = projected_visitors

    impact["expected_control_clicks"] = (

        impact["control_rate_pct"]

        / 100

        * projected_visitors
    )

    impact["expected_treatment_clicks"] = (

        impact["treatment_rate_pct"]

        / 100

        * projected_visitors
    )

    impact["additional_demo_clicks"] = (

        impact["absolute_uplift_pp"]

        / 100

        * projected_visitors
    )

    impact["lower_estimate_clicks"] = (

        impact["ci_lower_pp"]

        / 100

        * projected_visitors
    )

    impact["upper_estimate_clicks"] = (

        impact["ci_upper_pp"]

        / 100

        * projected_visitors
    )

    return impact

# Sample size scenarios

def build_sample_size_plan(

    baseline_rate=0.10,

    improvements_pp=(1, 2, 3, 4, 5),

    experiment_count=10
):

    if experiment_count < 1:

        raise ValueError(
            "Experiment count must be positive."
        )

    rows = []

    for improvement in improvements_pp:

        target_rate = (

            round(

                baseline_rate + improvement / 100,

                12
            )
        )

        standard_size = required_sample_size(

            baseline_rate,

            target_rate
        )

        conservative_size = required_sample_size(

            baseline_rate,

            target_rate,

            alpha=ALPHA / experiment_count
        )

        rows.append({

            "baseline_rate_pct": baseline_rate * 100,

            "target_rate_pct": target_rate * 100,

            "minimum_detectable_effect_pp": improvement,

            "power_pct": POWER * 100,

            "alpha": ALPHA,

            "visitors_per_group": standard_size,

            "total_required_visitors": standard_size * 2,

            "bonferroni_visitors_per_group":
                conservative_size,

            "bonferroni_total_required":
                conservative_size * 2
        })

    return pd.DataFrame(rows)

# Chart 1 — Control versus treatment

def plot_conversion_rates(results):

    data = results.sort_values(

        "absolute_uplift_pp",

        ascending=False
    )

    chart = data.set_index(

        "experiment_name"

    )[[

        "control_rate_pct",

        "treatment_rate_pct"
    ]].copy()

    chart.columns = [

        "Control A",

        "Treatment B"
    ]

    ax = chart.plot(

        kind="bar",

        figsize=(15, 7),

        color=[

            "#64748B",

            "#2563EB"
        ],

        width=0.75
    )

    ax.set_title(

        "A/B Experiment Conversion Rates",

        fontsize=16,

        fontweight="bold"
    )

    ax.set_xlabel("Experiment")

    ax.set_ylabel("Demo click conversion (%)")

    ax.tick_params(

        axis="x",

        rotation=30
    )

    ax.grid(

        axis="y",

        alpha=0.2
    )

    ax.legend()

    fig = ax.get_figure()

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "01_conversion_comparison.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Chart 2 — Confidence interval forest plot

def plot_confidence_intervals(results):

    data = results.sort_values(

        "absolute_uplift_pp"
    )

    fig, ax = plt.subplots(

        figsize=(13, 8)
    )

    for position, row in enumerate(

        data.itertuples(index=False)
    ):

        if row.recommendation == "Rollout candidate":

            color = "#059669"

        elif row.recommendation == "Retain control":

            color = "#DC2626"

        else:

            color = "#64748B"

        lower_error = (

            row.absolute_uplift_pp

            - row.ci_lower_pp
        )

        upper_error = (

            row.ci_upper_pp

            - row.absolute_uplift_pp
        )

        ax.errorbar(

            row.absolute_uplift_pp,

            position,

            xerr=[

                [lower_error],

                [upper_error]
            ],

            fmt="o",

            color=color,

            capsize=5,

            markersize=8,

            linewidth=2
        )

    ax.axvline(

        0,

        color="#DC2626",

        linestyle="--",

        linewidth=1.5,

        label="No improvement"
    )

    ax.axvline(

        MINIMUM_UPLIFT_PP,

        color="#D97706",

        linestyle=":",

        linewidth=1.5,

        label="Business threshold"
    )

    ax.set_yticks(

        range(len(data)),

        labels=data["experiment_name"]
    )

    ax.set_title(

        "Experiment Uplift and Individual 95% Confidence Intervals",

        fontsize=15,

        fontweight="bold"
    )

    ax.set_xlabel(

        "Absolute conversion uplift (percentage points)"
    )

    ax.grid(

        axis="x",

        alpha=0.2
    )

    ax.legend()

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "02_confidence_intervals.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Chart 3 — Sample size planning

def plot_sample_sizes(plan):

    fig, ax = plt.subplots(

        figsize=(12, 6)
    )

    ax.plot(

        plan["minimum_detectable_effect_pp"],

        plan["visitors_per_group"],

        marker="o",

        linewidth=2.5,

        color="#2563EB",

        label="Single experiment"
    )

    ax.plot(

        plan["minimum_detectable_effect_pp"],

        plan["bonferroni_visitors_per_group"],

        marker="o",

        linewidth=2.5,

        color="#0D9488",

        label="Ten-experiment conservative plan"
    )

    ax.axhline(

        2500,

        color="#DC2626",

        linestyle="--",

        label="Current sample per group"
    )

    ax.set_title(

        "Required Sample Size by Target Improvement",

        fontsize=15,

        fontweight="bold"
    )

    ax.set_xlabel(

        "Minimum detectable improvement (percentage points)"
    )

    ax.set_ylabel("Required visitors per group")

    ax.grid(alpha=0.2)

    ax.legend()

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "03_sample_size_planning.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Main excecution pipeline

def main():

    print("=" * 75)

    print("IM CLOUD TECHNOLOGIES")

    print("A/B TESTING AND STATISTICAL EXPERIMENTATION")

    print("=" * 75)

    REPORT_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    CHART_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    print("\nLoading experiment data...")

    data = load_experiments()

    validate_experiments(data)

    print("Experiment validation: PASS")

    print(f"Experiments: {len(data)}")

    print(

        f"Visitor assignments: "

        f"{data['total_assignments'].sum():,}"
    )

    print("\nRunning two-proportion Z-tests...")

    results = analyze_experiments(data)

    impact = simulate_business_impact(results)

    sample_plan = build_sample_size_plan()

    candidates = results.loc[

        results["recommendation"] == "Rollout candidate"

    ].copy()

    reports = {

        "experiment_baseline": data,

        "statistical_test_results": results,

        "rollout_candidates": candidates,

        "business_impact_scenarios": impact,

        "sample_size_planning": sample_plan
    }

    for name, frame in reports.items():

        frame.to_csv(

            REPORT_DIR / f"{name}.csv",

            index=False,

            float_format="%.10g"
        )

    print("Generating experiment visualizations...")

    plot_conversion_rates(results)

    plot_confidence_intervals(results)

    plot_sample_sizes(sample_plan)

    print("\nEXPERIMENT RESULTS")

    print(

        results[[

            "experiment_name",

            "control_rate_pct",

            "treatment_rate_pct",

            "absolute_uplift_pp",

            "relative_uplift_pct"

        ]].round(2).to_string(index=False)
    )

    print("\nSTATISTICAL SIGNIFICANCE")

    print(

        results[[

            "experiment_name",

            "z_statistic",

            "p_value",

            "adjusted_p_value",

            "adjusted_significant"

        ]].round(8).to_string(index=False)
    )

    print("\nEXPERIMENT RECOMMENDATIONS")

    print(

        results[[

            "experiment_name",

            "absolute_uplift_pp",

            "ci_lower_pp",

            "ci_upper_pp",

            "recommendation"

        ]].round(3).to_string(index=False)
    )

    print("\nROLLOUT CANDIDATES")

    print(

        impact.loc[

            impact["recommendation"] == "Rollout candidate",

            [

                "experiment_name",

                "projected_visitors",

                "additional_demo_clicks",

                "lower_estimate_clicks",

                "upper_estimate_clicks"
            ]

        ].round(2).to_string(index=False)
    )

    print("\nSAMPLE SIZE PLANNING")

    print(

        sample_plan[[

            "minimum_detectable_effect_pp",

            "visitors_per_group",

            "total_required_visitors",

            "bonferroni_visitors_per_group"

        ]].to_string(index=False)
    )

    print("\nSUMMARY")

    print(

        "Raw significant experiments:",

        int(results["raw_significant"].sum())
    )

    print(

        "Holm-adjusted significant experiments:",

        int(results["adjusted_significant"].sum())
    )

    print(

        "Rollout candidates:",

        len(candidates)
    )

    print(

        "Inconclusive experiments:",

        int(

            results["recommendation"]

            .eq("Inconclusive")

            .sum()
        )
    )

    print(f"Reports generated: {len(reports)}")

    print("Charts generated: 3")

    print("Report directory:", REPORT_DIR)

    print("\nEXPERIMENT ANALYSIS COMPLETED")


if __name__ == "__main__":

    main()
    

