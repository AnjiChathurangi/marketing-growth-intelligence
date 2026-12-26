from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from matplotlib.ticker import StrMethodFormatter

from src.database.load_postgres import connect


PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORT_DIR = (

    PROJECT_ROOT

    / "reports"

    / "analytics"

    / "crm_saas"
)

CHART_DIR = REPORT_DIR / "charts"


ASSUMED_GROSS_MARGIN = 0.75

OBSERVATION_END = pd.Timestamp("2026-01-01")

# Load the data

QUERIES = {

    "customers": """

        SELECT *

        FROM analytics.v_customer_value

        ORDER BY customer_id
    """,

    "monthly": """

        SELECT *

        FROM analytics.v_saas_monthly

        ORDER BY month
    """,

    "cohorts": """

        SELECT *

        FROM analytics.v_customer_cohorts

        ORDER BY cohort_month, cohort_age
    """,

    "channels": """

        SELECT *

        FROM analytics.v_channel_kpis

        ORDER BY channel_id
    """,

    "pipeline": """

        SELECT

            status,

            COUNT(*) AS opportunities,

            SUM(deal_cents) / 100.0 AS deal_value_usd

        FROM marketing.opportunities

        GROUP BY status

        ORDER BY status
    """
}


def load_datasets():

    datasets = {}

    with connect() as connection:

        with connection.cursor() as cursor:

            for name, query in QUERIES.items():

                cursor.execute(query)

                columns = [

                    column.name

                    for column in cursor.description
                ]

                datasets[name] = pd.DataFrame.from_records(

                    cursor.fetchall(),

                    columns=columns,

                    coerce_float=True
                )

    date_columns = {

        "customers": [

            "customer_since",

            "start_at",

            "cancelled_at",

            "cohort_month"
        ],

        "monthly": ["month"],

        "cohorts": [

            "cohort_month",

            "reporting_month"
        ]
    }

    for name, columns in date_columns.items():

        for column in columns:

            datasets[name][column] = pd.to_datetime(

                datasets[name][column]
            )

    return datasets


# Financial and subscription validation

def validate_datasets(customers, monthly):

    if customers.empty or monthly.empty:

        raise ValueError(
            "CRM datasets cannot be empty."
        )

    if customers["customer_id"].duplicated().any():

        raise ValueError(
            "Expected one subscription per customer."
        )

    if customers["subscription_id"].duplicated().any():

        raise ValueError(
            "Duplicate subscription identifiers."
        )

    financial_difference = (

        customers["invoiced_usd"]

        - customers["collected_usd"]

        - customers["unpaid_usd"]
    )

    if financial_difference.isna().any():

        raise ValueError(
            "Missing financial values."
        )

    if (financial_difference.abs() > 0.005).any():

        raise ValueError(
            "Customer financial reconciliation failed."
        )

    if not monthly[

        "customer_reconciliation"

    ].eq("PASS").all():

        raise ValueError(
            "Customer movement reconciliation failed."
        )

    if not monthly[

        "mrr_reconciliation"

    ].eq("PASS").all():

        raise ValueError(
            "MRR reconciliation failed."
        )

    if monthly["month"].duplicated().any():

        raise ValueError(
            "Duplicate reporting months."
        )

    if not monthly["month"].is_monotonic_increasing:

        raise ValueError(
            "Reporting months must be chronological."
        )

    if len(monthly) > 1:

        opening = monthly[

            "opening_customers"

        ].iloc[1:].to_numpy()

        previous_closing = monthly[

            "closing_customers"

        ].iloc[:-1].to_numpy()

        if not (opening == previous_closing).all():

            raise ValueError(
                "Customer balance discontinuity."
            )

        opening_mrr = monthly[

            "opening_mrr_usd"

        ].iloc[1:].to_numpy()

        previous_mrr = monthly[

            "closing_mrr_usd"

        ].iloc[:-1].to_numpy()

        if not (

            abs(opening_mrr - previous_mrr) < 0.005

        ).all():

            raise ValueError(
                "MRR balance discontinuity."
            )

    return True

# Channel acquisition economics

def calculate_channel_economics(customers, channels):

    customer_summary = (

        customers.groupby("channel_id")

        .agg(

            acquired_customers=("customer_id", "nunique"),

            total_collections_usd=("collected_usd", "sum"),

            avg_observed_value_usd=("collected_usd", "mean"),

            median_observed_value_usd=(
                "collected_usd",
                "median"
            ),

            unpaid_usd=("unpaid_usd", "sum")
        )

        .reset_index()
    )

    result = channels[[

        "channel_id",

        "channel",

        "spend_usd"

    ]].merge(

        customer_summary,

        on="channel_id",

        how="left",

        validate="one_to_one"
    )

    result["marketing_cac_usd"] = (

        result["spend_usd"]

        / result["acquired_customers"].replace(

            0,

            float("nan")
        )
    )

    result["observed_value_to_cac"] = (

        result["avg_observed_value_usd"]

        / result["marketing_cac_usd"].replace(

            0,

            float("nan")
        )
    )

    result["collections_minus_spend_usd"] = (

        result["total_collections_usd"]

        - result["spend_usd"]
    )

    return result.sort_values(

        "total_collections_usd",

        ascending=False
    )

# Customer value and CLV scenario

def estimate_clv(

    arpa,

    monthly_churn,

    gross_margin=ASSUMED_GROSS_MARGIN
):

    if not 0 < gross_margin <= 1:

        raise ValueError(
            "Gross margin must be between 0 and 1."
        )

    if arpa < 0:

        raise ValueError(
            "ARPA cannot be negative."
        )

    if not 0 <= monthly_churn <= 1:

        raise ValueError(
            "Churn must be between 0 and 1."
        )

    if monthly_churn == 0:

        return float("nan")

    return (

        arpa

        * gross_margin

        / monthly_churn
    )


def calculate_customer_value(customers, monthly, channels):

    total_customers = customers["customer_id"].nunique()

    if total_customers == 0:

        raise ValueError(
            "No customers available."
        )

    spend = channels["spend_usd"].sum()

    marketing_cac = spend / total_customers

    observed_value = customers["collected_usd"].mean()

    mature = customers.loc[

        customers["cohort_month"]

        + pd.DateOffset(months=12)

        <= OBSERVATION_END
    ]

    latest = monthly.iloc[-1]

    recent = monthly.tail(12)

    opening_exposure = recent[

        "opening_customers"

    ].sum()

    if opening_exposure <= 0:

        raise ValueError(
            "Insufficient churn exposure."
        )

    weighted_churn = (

        recent["opening_customers_lost"].sum()

        / opening_exposure
    )

    arpa = (

        latest["closing_mrr_usd"]

        / latest["closing_customers"]

        if latest["closing_customers"] > 0

        else float("nan")
    )

    clv = estimate_clv(

        arpa,

        weighted_churn
    )

    return pd.DataFrame([{

        "customers": total_customers,

        "marketing_spend_usd": spend,

        "marketing_cac_usd": marketing_cac,

        "avg_observed_collections_usd": observed_value,

        "mature_customers": len(mature),

        "avg_first_12_month_collections_usd": (

            mature["first_12_month_usd"].mean()
        ),

        "latest_arpa_usd": arpa,

        "weighted_monthly_churn_pct": (

            weighted_churn * 100
        ),

        "assumed_gross_margin_pct": (

            ASSUMED_GROSS_MARGIN * 100
        ),

        "illustrative_clv_usd": clv,

        "illustrative_clv_to_marketing_cac": (

            clv / marketing_cac

            if marketing_cac > 0

            else float("nan")
        )
    }])

# Payment failure analysis

def analyze_payment_failures(customers):

    result = (

        customers.groupby("channel")

        .agg(

            customers=("customer_id", "nunique"),

            invoices=("invoices", "sum"),

            failed_invoices=("failed_invoices", "sum"),

            invoiced_usd=("invoiced_usd", "sum"),

            collected_usd=("collected_usd", "sum"),

            unpaid_usd=("unpaid_usd", "sum")
        )

        .reset_index()
    )

    result["invoice_failure_pct"] = (

        result["failed_invoices"]

        / result["invoices"].replace(

            0,

            float("nan")
        )

        * 100
    )

    result["unpaid_value_pct"] = (

        result["unpaid_usd"]

        / result["invoiced_usd"].replace(

            0,

            float("nan")
        )

        * 100
    )

    result["collection_rate_pct"] = (

        result["collected_usd"]

        / result["invoiced_usd"].replace(

            0,

            float("nan")
        )

        * 100
    )

    return result.sort_values(

        "unpaid_usd",

        ascending=False
    )

# Payment recovery scenarios

def simulate_payment_recovery(

    unpaid_usd,

    recovery_rates=(0.10, 0.25, 0.50, 0.75)
):

    if unpaid_usd < 0:

        raise ValueError(
            "Unpaid value cannot be negative."
        )

    rows = []

    for rate in recovery_rates:

        if not 0 <= rate <= 1:

            raise ValueError(
                "Recovery rate must be between 0 and 1."
            )

        recovered = unpaid_usd * rate

        rows.append({

            "recovery_rate_pct": rate * 100,

            "original_unpaid_usd": unpaid_usd,

            "potential_recovery_usd": recovered,

            "remaining_unpaid_usd": (

                unpaid_usd - recovered
            )
        })

    return pd.DataFrame(rows)

# Customer value segmentation

def segment_customers(customers):

    result = customers.copy()

    if result.empty:

        raise ValueError(
            "No customers available."
        )

    result["value_percentile"] = (

        result["collected_usd"]

        .rank(

            method="average",

            pct=True
        )
    )

    result["value_segment"] = pd.cut(

        result["value_percentile"],

        bins=[0, 0.50, 0.80, 0.95, 1.0],

        labels=[

            "Standard",

            "Medium Value",

            "High Value",

            "Top Value"
        ],

        include_lowest=True
    )

    result["payment_risk"] = "No failed payments"

    result.loc[

        result["failed_invoices"] > 0,

        "payment_risk"

    ] = "Payment review"

    return result


def summarize_segments(customers):

    return (

        customers.groupby(

            "value_segment",

            observed=True
        )

        .agg(

            customers=("customer_id", "nunique"),

            collected_usd=("collected_usd", "sum"),

            avg_collected_usd=("collected_usd", "mean"),

            unpaid_usd=("unpaid_usd", "sum"),

            avg_contract_usd=(

                "monthly_contract_usd",

                "mean"
            )
        )

        .reset_index()
    )

# Cohort retention matrix

def build_retention_matrix(cohorts):

    if cohorts.duplicated(

        ["cohort_month", "cohort_age"]

    ).any():

        raise ValueError(
            "Duplicate cohort observations."
        )

    if not cohorts["retention_pct"].between(

        0,

        100

    ).all():

        raise ValueError(
            "Invalid cohort retention percentage."
        )

    matrix = cohorts.pivot(

        index="cohort_month",

        columns="cohort_age",

        values="retention_pct"
    )

    matrix = matrix.sort_index()

    matrix.index = matrix.index.strftime(
        "%Y-%m"
    )

    matrix.columns = [

        f"M{int(column)}"

        for column in matrix.columns
    ]

    return matrix


def calculate_weighted_retention(cohorts):

    result = (

        cohorts.groupby("cohort_age")

        .agg(

            observed_cohorts=("cohort_month", "nunique"),

            eligible_customers=("cohort_size", "sum"),

            retained_customers=("retained_customers", "sum")
        )

        .reset_index()
    )

    result["weighted_retention_pct"] = (

        result["retained_customers"]

        / result["eligible_customers"].replace(

            0,

            float("nan")
        )

        * 100
    )

    return result

# Chart 1 — Recurring revenue growth

def plot_recurring_revenue(monthly):

    fig, ax = plt.subplots(figsize=(13, 6))

    ax.plot(

        monthly["month"],

        monthly["closing_mrr_usd"],

        color="#2563EB",

        linewidth=2.5,

        label="Closing MRR"
    )

    ax.fill_between(

        monthly["month"],

        monthly["closing_mrr_usd"],

        alpha=0.12,

        color="#2563EB"
    )

    ax.set_title(

        "Monthly Recurring Revenue Growth",

        fontsize=16,

        fontweight="bold"
    )

    ax.yaxis.set_major_formatter(

        StrMethodFormatter("${x:,.0f}")
    )

    ax.set_ylabel("USD")

    ax.grid(alpha=0.2)

    ax.legend()

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "01_recurring_revenue.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Chart 2 — Customer acquisition and cancellations

def plot_customer_movement(monthly):

    fig, ax = plt.subplots(figsize=(14, 6))

    ax.bar(

        monthly["month"],

        monthly["new_customers"],

        width=20,

        color="#0D9488",

        label="New customers"
    )

    ax.bar(

        monthly["month"],

        -monthly["cancelled_customers"],

        width=20,

        color="#DC2626",

        label="Cancelled customers"
    )

    ax.axhline(

        0,

        color="#1E293B",

        linewidth=1
    )

    ax.set_title(

        "Customer Acquisition and Cancellation Trends",

        fontsize=15,

        fontweight="bold"
    )

    ax.set_ylabel("Customers")

    ax.legend()

    ax.grid(axis="y", alpha=0.2)

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "02_customer_movement.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Chart 3 — Customer and revenue churn

def plot_churn(monthly):

    fig, ax = plt.subplots(figsize=(13, 6))

    ax.plot(

        monthly["month"],

        monthly["customer_churn_pct"],

        label="Customer churn",

        color="#DC2626",

        linewidth=2
    )

    ax.plot(

        monthly["month"],

        monthly["revenue_churn_pct"],

        label="Revenue churn",

        color="#D97706",

        linewidth=2
    )

    ax.set_title(

        "Monthly Customer and Revenue Churn",

        fontsize=15,

        fontweight="bold"
    )

    ax.set_ylabel("Churn (%)")

    ax.legend()

    ax.grid(alpha=0.2)

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "03_churn_trends.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Chart 4 — Cohort retention heatmap

def plot_retention_heatmap(matrix):

    fig, ax = plt.subplots(figsize=(18, 12))

    cmap = plt.get_cmap("YlGnBu").with_extremes(

        bad="#F1F5F9"

    )

    image = ax.imshow(

        matrix.to_numpy(dtype=float),

        cmap=cmap,

        aspect="auto",

        vmin=0,

        vmax=100
    )

    ax.set_xticks(

        range(len(matrix.columns)),

        labels=matrix.columns,

        rotation=45
    )

    ax.set_yticks(

        range(len(matrix.index)),

        labels=matrix.index
    )

    ax.set_title(

        "Customer Retention by Acquisition Cohort",

        fontsize=17,

        fontweight="bold",

        pad=20
    )

    ax.set_xlabel("Months since acquisition")

    ax.set_ylabel("Acquisition cohort")

    colorbar = fig.colorbar(

        image,

        ax=ax,

        shrink=0.8
    )

    colorbar.set_label("Retention (%)")

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "04_cohort_retention.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Chart 5 — Payment failures by channel

def plot_payment_failures(payments):

    data = payments.sort_values("unpaid_usd")

    fig, ax = plt.subplots(figsize=(12, 7))

    bars = ax.barh(

        data["channel"],

        data["unpaid_usd"],

        color="#D97706"
    )

    ax.bar_label(

        bars,

        labels=[

            f"${value:,.0f}"

            for value in data["unpaid_usd"]
        ],

        padding=5
    )

    ax.margins(x=0.2)

    ax.set_title(

        "Uncollected Invoice Value by Channel",

        fontsize=15,

        fontweight="bold"
    )

    ax.set_xlabel("Unpaid amount (USD)")

    ax.grid(axis="x", alpha=0.2)

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "05_payment_failures.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Main execution pipeline

def main():

    print("=" * 75)

    print("IM CLOUD TECHNOLOGIES")

    print("CRM AND SAAS REVENUE INTELLIGENCE")

    print("=" * 75)

    REPORT_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    CHART_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    datasets = load_datasets()

    customers = datasets["customers"]

    monthly = datasets["monthly"]

    channels = datasets["channels"]

    cohorts = datasets["cohorts"]

    pipeline = datasets["pipeline"]

    validate_datasets(customers, monthly)

    print("\nCRM financial validation: PASS")

    economics = calculate_channel_economics(

        customers,

        channels
    )

    value = calculate_customer_value(

        customers,

        monthly,

        channels
    )

    payments = analyze_payment_failures(customers)

    recovery = simulate_payment_recovery(

        customers["unpaid_usd"].sum()
    )

    segmented = segment_customers(customers)

    segments = summarize_segments(segmented)

    matrix = build_retention_matrix(cohorts)

    retention = calculate_weighted_retention(cohorts)

    reports = {

        "customer_financial_profiles": segmented,

        "monthly_saas_metrics": monthly,

        "channel_acquisition_economics": economics,

        "customer_value_summary": value,

        "payment_failure_analysis": payments,

        "payment_recovery_scenarios": recovery,

        "customer_value_segments": segments,

        "cohort_retention_matrix": matrix.reset_index(),

        "weighted_cohort_retention": retention,

        "sales_pipeline": pipeline
    }

    for name, frame in reports.items():

        frame.to_csv(

            REPORT_DIR / f"{name}.csv",

            index=False,

            float_format="%.4f"
        )

    plot_recurring_revenue(monthly)

    plot_customer_movement(monthly)

    plot_churn(monthly)

    plot_retention_heatmap(matrix)

    plot_payment_failures(payments)

    latest = monthly.iloc[-1]

    print("\nLATEST SAAS METRICS")

    print(

        latest[[

            "month",

            "opening_customers",

            "new_customers",

            "cancelled_customers",

            "closing_customers",

            "closing_mrr_usd",

            "arr_usd",

            "arpa_usd",

            "customer_churn_pct",

            "customer_retention_pct",

            "revenue_churn_pct",

            "nrr_pct"

        ]].to_string()
    )

    print("\nCUSTOMER VALUE")

    print(

        value.round(2).T.to_string(header=False)
    )

    print("\nCHANNEL ECONOMICS")

    print(

        economics[[

            "channel",

            "acquired_customers",

            "marketing_cac_usd",

            "avg_observed_value_usd",

            "observed_value_to_cac"

        ]].round(2).to_string(index=False)
    )

    print("\nCOHORT RETENTION")

    print(

        retention.loc[

            retention["cohort_age"].isin(

                [0, 1, 2, 3, 5, 11, 17, 23, 35]
            )

        ].round(2).to_string(index=False)
    )

    print("\nCUSTOMER SEGMENTS")

    print(

        segments.round(2).to_string(index=False)
    )

    print("\nPAYMENT RECOVERY SCENARIOS")

    print(

        recovery.round(2).to_string(index=False)
    )

    print("\nSALES PIPELINE")

    print(

        pipeline.to_string(index=False)
    )

    print("\nSUMMARY")

    print(f"Customers: {len(customers):,}")

    print(f"Reporting months: {len(monthly)}")

    print(

        f"Failed invoices: "

        f"{customers['failed_invoices'].sum():,.0f}"
    )

    print(

        f"Unpaid amount: "

        f"${customers['unpaid_usd'].sum():,.2f}"
    )

    print(f"Reports generated: {len(reports)}")

    print("Charts generated: 5")

    print("Customer reconciliation: PASS")

    print("MRR reconciliation: PASS")

    print("Financial reconciliation: PASS")

    print("Report directory:", REPORT_DIR)

    print("\nCRM AND SAAS ANALYSIS COMPLETED")


if __name__ == "__main__":

    main()
