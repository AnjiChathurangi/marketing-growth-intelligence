from pathlib import Path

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
    / "customer_journey"
)

CHART_DIR = REPORT_DIR / "charts"


STAGES = {

    "sessions": "Website Sessions",

    "viewed_service": "View Service",

    "requested_demo": "Request Demo",

    "generated_lead": "Generate Lead",

    "became_opportunity": "Sales Opportunity",

    "became_customer": "Customer"
}

# Load customer journey records

def load_customer_journey():

    query = """

        SELECT

            session_id,
            visitor_id,
            channel_id,
            channel,
            device,

            started_at,

            viewed_service,
            viewed_pricing,
            requested_demo,
            generated_lead,
            became_opportunity,
            became_customer,

            opportunity_status,

            minutes_to_demo,
            minutes_to_lead,
            days_to_opportunity,
            days_to_customer,

            collected_usd

        FROM analytics.v_customer_journey

        ORDER BY session_id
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

    data["started_at"] = pd.to_datetime(
        data["started_at"]
    )

    data["sessions"] = 1

    return data

# Validate the customer journey

def validate_journey(data):

    if data.empty:

        raise ValueError(
            "Customer journey dataset is empty."
        )

    if data["session_id"].isna().any():

        raise ValueError(
            "Missing session identifiers."
        )

    if data["session_id"].duplicated().any():

        raise ValueError(
            "Duplicate sessions detected."
        )

    stage_columns = list(STAGES.keys())

    for column in stage_columns + ["viewed_pricing"]:

        if not data[column].isin([0, 1]).all():

            raise ValueError(
                f"Invalid binary values in {column}"
            )

    if not data["sessions"].eq(1).all():

        raise ValueError(
            "Each row must represent one session."
        )

    for current, next_stage in zip(

        stage_columns,

        stage_columns[1:]
    ):

        invalid = data[next_stage] > data[current]

        if invalid.any():

            raise ValueError(

                f"Invalid funnel transition: "

                f"{current} -> {next_stage}"
            )

    if (data["collected_usd"] < 0).any():

        raise ValueError(
            "Negative collections detected."
        )

    duration_columns = [

        "minutes_to_demo",

        "minutes_to_lead",

        "days_to_opportunity",

        "days_to_customer"
    ]

    for column in duration_columns:

        if (data[column].dropna() < 0).any():

            raise ValueError(
                f"Negative duration in {column}"
            )

    return True

# Safe percentage calculation

def percentage(numerator, denominator):

    if denominator == 0:

        return float("nan")

    return numerator / denominator * 100

# Calculate funnel metrics

def calculate_funnel(data):

    counts = {

        column: int(data[column].sum())

        for column in STAGES
    }

    first_count = counts["sessions"]

    rows = []

    stage_columns = list(STAGES.keys())

    for index, column in enumerate(stage_columns):

        current_count = counts[column]

        if index < len(stage_columns) - 1:

            next_column = stage_columns[index + 1]

            next_count = counts[next_column]

            abandoned = current_count - next_count

            conversion = percentage(

                next_count,

                current_count
            )

            abandonment = percentage(

                abandoned,

                current_count
            )

            next_name = STAGES[next_column]

        else:

            next_count = None

            abandoned = None

            conversion = None

            abandonment = None

            next_name = None

        rows.append({

            "step": index + 1,

            "stage": STAGES[column],

            "next_stage": next_name,

            "stage_count": current_count,

            "next_stage_count": next_count,

            "abandoned": abandoned,

            "conversion_pct": conversion,

            "abandonment_pct": abandonment,

            "retention_from_start_pct": percentage(

                current_count,

                first_count
            )
        })

    return pd.DataFrame(rows).round(4)

# Device and channel segmentation

def calculate_segment_performance(data, segment):

    result = (

        data.groupby(
            segment,
            dropna=False
        )

        .agg(

            sessions=("session_id", "size"),

            service_views=("viewed_service", "sum"),

            pricing_views=("viewed_pricing", "sum"),

            demos=("requested_demo", "sum"),

            leads=("generated_lead", "sum"),

            opportunities=("became_opportunity", "sum"),

            customers=("became_customer", "sum"),

            collected_usd=("collected_usd", "sum")
        )

        .reset_index()
    )

    ratios = {

        "session_to_demo_pct": (
            "demos", "sessions"
        ),

        "demo_to_lead_pct": (
            "leads", "demos"
        ),

        "lead_to_opportunity_pct": (
            "opportunities", "leads"
        ),

        "opportunity_to_customer_pct": (
            "customers", "opportunities"
        ),

        "lead_to_customer_pct": (
            "customers", "leads"
        ),

        "session_to_customer_pct": (
            "customers", "sessions"
        )
    }

    for name, (numerator, denominator) in ratios.items():

        result[name] = (

            result[numerator]

            / result[denominator].replace(
                0,
                float("nan")
            )

            * 100
        )

    result["collections_per_session_usd"] = (

        result["collected_usd"]

        / result["sessions"]
    )

    return result.round(4)

# Sales-cycle analysis

def analyze_sales_cycle(data):

    metrics = [

        "minutes_to_demo",

        "minutes_to_lead",

        "days_to_opportunity",

        "days_to_customer"
    ]

    rows = []

    for metric in metrics:

        values = data[metric].dropna()

        rows.append({

            "metric": metric,

            "observations": len(values),

            "average": values.mean(),

            "median": values.median(),

            "minimum": values.min(),

            "maximum": values.max(),

            "p75": values.quantile(0.75),

            "p90": values.quantile(0.90),

            "standard_deviation": values.std()
        })

    return pd.DataFrame(rows).round(2)

# Growth opportunity simulation

def simulate_growth(

    data,

    improvements=(0.01, 0.02, 0.05)
):

    leads = int(
        data["generated_lead"].sum()
    )

    opportunities = int(
        data["became_opportunity"].sum()
    )

    customers = int(
        data["became_customer"].sum()
    )

    collections = data["collected_usd"].sum()

    if min(leads, opportunities, customers) <= 0:

        raise ValueError(
            "Insufficient funnel observations."
        )

    qualification_rate = opportunities / leads

    closing_rate = customers / opportunities

    average_collection = collections / customers

    scenarios = []

    for improvement in improvements:

        if improvement < 0:

            raise ValueError(
                "Improvement cannot be negative."
            )

        new_rate = min(

            qualification_rate + improvement,

            1.0
        )

        expected_opportunities = leads * new_rate

        expected_customers = (

            expected_opportunities

            * closing_rate
        )

        additional_customers = (

            expected_customers - customers
        )

        scenarios.append({

            "improvement_pp": (

                new_rate - qualification_rate

            ) * 100,

            "baseline_qualification_pct": (

                qualification_rate * 100
            ),

            "target_qualification_pct": (

                new_rate * 100
            ),

            "expected_opportunities": (

                expected_opportunities
            ),

            "expected_customers": expected_customers,

            "additional_customers": additional_customers,

            "historical_collections_per_customer_usd": (

                average_collection
            ),

            "illustrative_additional_collections_usd": (

                additional_customers

                * average_collection
            )
        })

    return pd.DataFrame(scenarios).round(2)

# Funnel visualization

def plot_funnel(funnel):

    fig, ax = plt.subplots(
        figsize=(13, 7)
    )

    colors = [

        "#1E3A8A",

        "#1D4ED8",

        "#2563EB",

        "#0891B2",

        "#0D9488",

        "#16A34A"
    ]

    bars = ax.barh(

        funnel["stage"],

        funnel["stage_count"],

        color=colors
    )

    ax.invert_yaxis()

    for bar, count, retention in zip(

        bars,

        funnel["stage_count"],

        funnel["retention_from_start_pct"]
    ):

        ax.text(

            bar.get_width() + 2000,

            bar.get_y() + bar.get_height() / 2,

            f"{count:,.0f} ({retention:.2f}%)",

            va="center",

            fontsize=10
        )

    ax.set_xlim(

        0,

        funnel["stage_count"].max() * 1.30
    )

    ax.set_title(

        "Customer Acquisition Funnel",

        fontsize=16,

        fontweight="bold"
    )

    ax.set_xlabel(
        "Sessions reaching each stage"
    )

    ax.grid(
        axis="x",
        alpha=0.2
    )

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "01_customer_funnel.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Conversion comparison visualization

def plot_segment_conversion(data, segment, filename):

    columns = [

        "session_to_demo_pct",

        "demo_to_lead_pct",

        "lead_to_opportunity_pct",

        "opportunity_to_customer_pct"
    ]

    chart_data = data.set_index(
        segment
    )[columns].copy()

    chart_data.columns = [

        "Session to Demo",

        "Demo to Lead",

        "Lead to Opportunity",

        "Opportunity to Customer"
    ]

    ax = chart_data.plot(

        kind="bar",

        figsize=(14, 7),

        color=[

            "#2563EB",

            "#0891B2",

            "#0D9488",

            "#D97706"
        ],

        width=0.8
    )

    ax.set_title(

        f"Funnel Conversion by {segment.title()}",

        fontsize=16,

        fontweight="bold"
    )

    ax.set_ylabel("Conversion rate (%)")

    ax.set_xlabel(segment.title())

    ax.set_ylim(0, 110)

    ax.tick_params(
        axis="x",
        rotation=35
    )

    ax.grid(
        axis="y",
        alpha=0.2
    )

    ax.legend(
        ncol=2,
        loc="upper right"
    )

    fig = ax.get_figure()

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / filename,

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Main excecution pipeline

def main():

    print("=" * 75)

    print("IM CLOUD TECHNOLOGIES")

    print("CUSTOMER JOURNEY AND FUNNEL ANALYTICS")

    print("=" * 75)

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    CHART_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("\nLoading customer journeys...")

    data = load_customer_journey()

    print(f"Sessions: {len(data):,}")

    print(
        f"Unique visitors: "
        f"{data['visitor_id'].nunique():,}"
    )

    validate_journey(data)

    print("Journey validation: PASS")

    funnel = calculate_funnel(data)

    devices = calculate_segment_performance(
        data,
        "device"
    )

    channels = calculate_segment_performance(
        data,
        "channel"
    )

    pricing = calculate_segment_performance(
        data,
        "viewed_pricing"
    )

    sales_cycle = analyze_sales_cycle(data)

    scenarios = simulate_growth(data)

    bottlenecks = (

        funnel.dropna(
            subset=["abandonment_pct"]
        )

        .sort_values(
            "abandonment_pct",
            ascending=False
        )
    )

    reports = {

        "customer_funnel": funnel,

        "device_funnel": devices,

        "channel_funnel": channels,

        "pricing_behavior": pricing,

        "sales_cycle": sales_cycle,

        "growth_scenarios": scenarios,

        "funnel_bottlenecks": bottlenecks
    }

    for name, frame in reports.items():

        frame.to_csv(

            REPORT_DIR / f"{name}.csv",

            index=False
        )

    plot_funnel(funnel)

    plot_segment_conversion(

        devices,

        "device",

        "02_device_funnel.png"
    )

    plot_segment_conversion(

        channels,

        "channel",

        "03_channel_funnel.png"
    )

    print("\nCUSTOMER FUNNEL")

    print(

        funnel[[

            "stage",

            "stage_count",

            "conversion_pct",

            "abandonment_pct"

        ]].round(2).to_string(index=False)
    )

    print("\nDEVICE PERFORMANCE")

    print(

        devices[[

            "device",

            "sessions",

            "leads",

            "opportunities",

            "customers",

            "lead_to_customer_pct"

        ]].round(2).to_string(index=False)
    )

    print("\nPRICING BEHAVIOR")

    print(

        pricing[[

            "viewed_pricing",

            "sessions",

            "leads",

            "customers",

            "lead_to_customer_pct"

        ]].round(2).to_string(index=False)
    )

    print("\nSALES CYCLE")

    print(
        sales_cycle.to_string(index=False)
    )

    print("\nGROWTH SCENARIOS")

    print(

        scenarios[[

            "improvement_pp",

            "target_qualification_pct",

            "additional_customers",

            "illustrative_additional_collections_usd"

        ]].to_string(index=False)
    )

    print("\nSUMMARY")

    print(
        f"Reports generated: {len(reports)}"
    )

    print("Charts generated: 3")

    print(

        f"Total collections: "

        f"${data['collected_usd'].sum():,.2f}"
    )

    print(

        f"Overall conversion: "

        f"{percentage(data['became_customer'].sum(), len(data)):.2f}%"
    )

    print("\nCUSTOMER JOURNEY ANALYSIS COMPLETED")


if __name__ == "__main__":

    main()
