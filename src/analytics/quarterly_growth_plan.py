# Configuration

from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORTS = PROJECT_ROOT / "reports"

OUTPUT_DIR = REPORTS / "management" / "q1_2026"


INPUTS = {

    "forecasts":
        "forecasting/quarterly_forecast_summary.csv",

    "forecast_quality":
        "forecasting/holdout_metrics.csv",

    "optimization":
        "analytics/optimization/channel_budget_allocation.csv",

    "experiments":
        "experiments/business_impact_scenarios.csv",

    "risks":
        "analytics/anomalies/monthly_anomaly_alerts.csv",

    "recovery":
        "analytics/crm_saas/payment_recovery_scenarios.csv",

    "attribution":
        "analytics/attribution/channel_attribution_comparison.csv",

    "sales_policy":
        "models/lead_scoring/evaluation/selected_sales_policy.csv"
}


TARGET_GROWTH = {

    "sessions": 0.05,

    "new_leads": 0.05,

    "opportunities": 0.05,

    "new_customers": 0.05,

    "collected_usd": 0.03,

    "mrr_usd": 0.03
}

# Load existing analytical reports

def load_management_inputs():

    datasets = {}

    for name, relative_path in INPUTS.items():

        path = REPORTS / relative_path

        if not path.exists():

            raise FileNotFoundError(

                f"Required analytical report missing: {path}"
            )

        datasets[name] = pd.read_csv(path)

    return datasets

# Create measurable KPI targets

def build_growth_targets(forecasts, quality):

    result = forecasts.merge(

        quality[[

            "target",

            "wape_pct",

            "improvement_vs_naive_pct"

        ]],

        on="target",

        how="left",

        validate="one_to_one"
    )

    if set(result["target"]) != set(TARGET_GROWTH):

        raise ValueError(
            "Unexpected quarterly KPI definitions."
        )

    if result["wape_pct"].isna().any():

        raise ValueError(
            "Missing forecast quality metrics."
        )

    result["target_growth_pct"] = (

        result["target"].map(TARGET_GROWTH)

        * 100
    )

    result["management_target"] = (

        result["base_forecast"]

        * (

            1 + result["target_growth_pct"] / 100
        )
    )

    count_metrics = [

        "sessions",

        "new_leads",

        "opportunities",

        "new_customers"
    ]

    count_mask = result["target"].isin(

        count_metrics
    )

    result.loc[

        count_mask,

        "management_target"

    ] = np.ceil(

        result.loc[

            count_mask,

            "management_target"
        ]
    )

    result["required_improvement"] = (

        result["management_target"]

        - result["base_forecast"]
    )

    result["forecast_review"] = "Monitor"

    result.loc[

        result["improvement_vs_naive_pct"] < 0,

        "forecast_review"

    ] = "Review baseline underperformance"

    result.loc[

        result["management_target"]

        > result["upper_scenario"],

        "target_feasibility"

    ] = "Above historical scenario range"

    result["target_feasibility"] = (

        result["target_feasibility"].fillna(

            "Within historical scenario range"
        )
    )

    return result

# Build and experiment roadmap

def build_experiment_roadmap(experiments):

    candidates = experiments.loc[

        experiments["recommendation"]

        == "Rollout candidate"

    ].copy()

    candidates = candidates.sort_values(

        "additional_demo_clicks",

        ascending=False

    ).reset_index(drop=True)

    candidates["priority"] = candidates.index + 1

    candidates["proposed_month"] = [

        ["January", "February", "March"][index % 3]

        for index in range(len(candidates))
    ]

    candidates["primary_kpi"] = (

        "Demo click conversion rate"
    )

    candidates["guardrail_kpi"] = (

        "Qualified lead conversion rate"
    )

    candidates["measurement_status"] = (

        "Future rollout pending"
    )

    return candidates

# Create management recommendations

def build_recommendations(datasets):

    optimization = datasets["optimization"]

    experiments = build_experiment_roadmap(

        datasets["experiments"]
    )

    recovery = datasets["recovery"]

    attribution = datasets["attribution"]

    policy = datasets["sales_policy"].iloc[0]

    risks = datasets["risks"]

    budget_moved = (

        optimization["change_usd"]

        .clip(lower=0)

        .sum()
    )

    lead_change = optimization[

        "estimated_lead_change"

    ].sum()

    customer_change = optimization[

        "estimated_customer_change"

    ].sum()

    recovery_row = recovery.loc[

        recovery["recovery_rate_pct"] == 25
    ]

    if len(recovery_row) != 1:

        raise ValueError(

            "Expected one 25% recovery scenario."
        )

    recovery_value = recovery_row.iloc[0][

        "potential_recovery_usd"
    ]

    discovery = attribution.nlargest(

        1,

        "first_vs_last_usd"

    ).iloc[0]

    rows = [

        {

            "priority": 1,

            "initiative": "Marketing budget reallocation",

            "finding": (

                "Historical lead acquisition efficiency "

                "varies across marketing channels."
            ),

            "reason": (

                "Channels have different historical "

                "lead and customer acquisition costs."
            ),

            "recommendation": (

                "Pilot constrained budget reallocation."
            ),

            "target": (

                f"Reallocate ${budget_moved:,.2f} "

                "without increasing total spending."
            ),

            "action": (

                "Test adjusted budgets and monitor "

                "lead quality weekly."
            ),

            "expected_impact": (

                f"{lead_change:.1f} additional leads and "

                f"{customer_change:.1f} additional customers "

                "under historical efficiency assumptions."
            ),

            "measured_result": "Pending pilot",

            "suggested_owner": "Marketing Manager"
        },

        {

            "priority": 2,

            "initiative": "Landing page optimization",

            "finding": (

                f"{len(experiments)} experiments met "

                "the rollout criteria."
            ),

            "reason": (

                "Observed improvements survived "

                "multiple-testing correction."
            ),

            "recommendation": (

                "Conduct controlled treatment rollouts."
            ),

            "target": (

                "Maintain at least 1 percentage point "

                "of demo click improvement."
            ),

            "action": (

                "Implement the experiment roadmap and "

                "monitor downstream lead quality."
            ),

            "expected_impact": (

                "Improved demo engagement subject "

                "to rollout validation."
            ),

            "measured_result": (

                "Historical simulated experiments evaluated. "

                "Future rollout pending."
            ),

            "suggested_owner": "Growth Analyst"
        },

        {

            "priority": 3,

            "initiative": "Predictive sales prioritization",

            "finding": (

                f"Historical top-capacity lift was "

                f"{policy['lift']:.2f}x."
            ),

            "reason": (

                "Predicted conversion probabilities "

                "differentiate lead conversion propensity."
            ),

            "recommendation": (

                "Pilot model-based lead prioritization."
            ),

            "target": (

                f"Prioritize the highest-ranked "

                f"{policy['capacity_pct']:.0f}% of leads."
            ),

            "action": (

                "Compare randomized sales routing "

                "against model-based prioritization."
            ),

            "expected_impact": (

                "Higher concentration of promising leads "

                "within available sales capacity."
            ),

            "measured_result": (

                f"{int(policy['identified_customers'])} "

                "historical converters identified in "

                f"{int(policy['selected_leads'])} selections."
            ),

            "suggested_owner": "Sales Manager"
        },

        {

            "priority": 4,

            "initiative": "Payment recovery",

            "finding": (

                "Failed invoices represent an "

                "uncollected revenue opportunity."
            ),

            "reason": (

                "Payment failures are recorded. "

                "Specific causes require investigation."
            ),

            "recommendation": (

                "Test payment reminder workflows."
            ),

            "target": "Recover 25% of unpaid invoice value.",

            "action": (

                "Design a controlled reminder experiment."
            ),

            "expected_impact": (

                f"${recovery_value:,.2f} potential recovery "

                "before recovery costs."
            ),

            "measured_result": "Pending experiment",

            "suggested_owner": "Finance Manager"
        },

        {

            "priority": 5,

            "initiative": "Attribution review",

            "finding": (

                f"{discovery['channel']} receives "

                f"${discovery['first_vs_last_usd']:,.2f} "

                "more first-touch credit."
            ),

            "reason": (

                "Early journey interactions receive "

                "different credit under attribution models."
            ),

            "recommendation": (

                "Review acquisition channels using "

                "multiple attribution methods."
            ),

            "target": (

                "Review attribution sensitivity "

                "for every tracked channel."
            ),

            "action": (

                "Compare monthly attribution reports "

                "before reallocating investment."
            ),

            "expected_impact": (

                "Better-informed channel investment decisions."
            ),

            "measured_result": (

                "Five historical attribution models reconciled."
            ),

            "suggested_owner": "Marketing Analyst"
        },

        {

            "priority": 6,

            "initiative": "Marketing risk monitoring",

            "finding": (

                f"{len(risks)} monitoring months "

                "were flagged for review."
            ),

            "reason": (

                "Performance diverged from the "

                "historical baseline."
            ),

            "recommendation": (

                "Investigate seasonal and campaign effects."
            ),

            "target": (

                "Review every high-priority alert "

                "within two business days."
            ),

            "action": (

                "Introduce scheduled performance monitoring."
            ),

            "expected_impact": (

                "Earlier identification of performance issues."
            ),

            "measured_result": (

                "Historical alerts identified. "

                "Operational follow-up pending."
            ),

            "suggested_owner": "Data Analyst"
        }
    ]

    return pd.DataFrame(rows)

# Executive quarterly summary

def build_executive_summary(datasets, targets):

    allocation = datasets["optimization"]

    policy = datasets["sales_policy"].iloc[0]

    forecast = targets.set_index("target")

    baseline_budget = allocation[

        "baseline_usd"

    ].sum()

    proposed_budget = allocation[

        "proposed_usd"

    ].sum()

    if not np.isclose(

        baseline_budget,

        proposed_budget,

        atol=0.005,

        rtol=0
    ):

        raise ValueError(

            "Management budget reconciliation failed."
        )

    expected_extra_leads = allocation[

        "estimated_lead_change"

    ].sum()

    lead_gap = forecast.loc[

        "new_leads",

        "required_improvement"
    ]

    return pd.DataFrame([{

        "planning_period": "2026 Q1 simulation",

        "baseline_budget_usd": baseline_budget,

        "proposed_budget_usd": proposed_budget,

        "budget_reallocated_usd": (

            allocation["change_usd"]

            .clip(lower=0)

            .sum()
        ),

        "base_leads": forecast.loc[

            "new_leads",

            "base_forecast"
        ],

        "target_leads": forecast.loc[

            "new_leads",

            "management_target"
        ],

        "estimated_budget_lead_change": (

            expected_extra_leads
        ),

        "remaining_lead_gap": max(

            0,

            lead_gap - expected_extra_leads
        ),

        "base_customers": forecast.loc[

            "new_customers",

            "base_forecast"
        ],

        "target_customers": forecast.loc[

            "new_customers",

            "management_target"
        ],

        "base_collections_usd": forecast.loc[

            "collected_usd",

            "base_forecast"
        ],

        "target_collections_usd": forecast.loc[

            "collected_usd",

            "management_target"
        ],

        "quarter_end_mrr_usd": forecast.loc[

            "mrr_usd",

            "base_forecast"
        ],

        "sales_capacity_pct": policy[

            "capacity_pct"
        ],

        "historical_model_lift": policy["lift"],

        "risk_alerts": len(datasets["risks"]),

        "forecast_reviews": int(

            targets["improvement_vs_naive_pct"]

            .lt(0)

            .sum()
        )
    }])

# Main execution pipeline

def main():

    print("=" * 75)

    print("IM CLOUD TECHNOLOGIES")

    print("QUARTERLY MARKETING GROWTH PLAN")

    print("=" * 75)

    OUTPUT_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    datasets = load_management_inputs()

    print(

        f"Analytical reports integrated: "

        f"{len(datasets)}"
    )

    targets = build_growth_targets(

        datasets["forecasts"],

        datasets["forecast_quality"]
    )

    roadmap = build_experiment_roadmap(

        datasets["experiments"]
    )

    recommendations = build_recommendations(

        datasets
    )

    executive = build_executive_summary(

        datasets,

        targets
    )

    reports = {

        "quarterly_kpi_targets": targets,

        "experiment_roadmap": roadmap,

        "management_recommendations": recommendations,

        "executive_summary": executive,

        "proposed_channel_budgets": (

            datasets["optimization"]
        )
    }

    for name, frame in reports.items():

        frame.to_csv(

            OUTPUT_DIR / f"{name}.csv",

            index=False,

            float_format="%.6f"
        )

    print("\nQUARTERLY KPI TARGETS")

    print(

        targets[[

            "metric",

            "base_forecast",

            "target_growth_pct",

            "management_target",

            "required_improvement"

        ]].round(2).to_string(index=False)
    )

    print("\nFORECAST QUALITY REVIEW")

    print(

        targets[[

            "metric",

            "wape_pct",

            "forecast_review",

            "target_feasibility"

        ]].round({

            "wape_pct": 2

        }).to_string(index=False)
    )

    print("\nEXPERIMENT ROADMAP")

    print(

        roadmap[[

            "priority",

            "proposed_month",

            "experiment_name",

            "absolute_uplift_pp"

        ]].to_string(index=False)
    )

    print("\nMANAGEMENT INITIATIVES")

    print(

        recommendations[[

            "priority",

            "initiative",

            "suggested_owner"

        ]].to_string(index=False)
    )

    print("\nEXECUTIVE SUMMARY")

    print(

        executive.T.to_string(header=False)
    )

    print("\nSUMMARY")

    print(f"Quarterly KPI targets: {len(targets)}")

    print(f"Planned experiments: {len(roadmap)}")

    print(

        f"Management initiatives: "

        f"{len(recommendations)}"
    )

    print(f"Reports generated: {len(reports)}")

    print("Budget reconciliation: PASS")

    print("Report directory:", OUTPUT_DIR)

    print("\nQUARTERLY GROWTH PLANNING COMPLETED")


if __name__ == "__main__":

    main()