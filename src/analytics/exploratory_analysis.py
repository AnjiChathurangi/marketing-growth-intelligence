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
    / "eda"
)

CHART_DIR = REPORT_DIR / "charts"


COLORS = {

    "primary": "#2563EB",

    "secondary": "#0D9488",

    "positive": "#16A34A",

    "negative": "#DC2626",

    "accent": "#D97706",

    "dark": "#1E293B",

    "grid": "#E2E8F0"
}

# Extract analytical data from PostgreSQL

QUERIES = {

    "channels": """
        SELECT *
        FROM analytics.v_channel_kpis
        ORDER BY channel_id
    """,

    "monthly": """
        SELECT *
        FROM analytics.v_monthly_performance
        ORDER BY month
    """,

    "channel_month": """
        SELECT *
        FROM analytics.v_channel_month
        ORDER BY month, channel_id
    """,

    "leads": """
        SELECT
            lead_id,
            channel_id,
            device,
            opportunity_id,
            customer_id,
            collected_usd

        FROM analytics.v_lead_outcomes

        ORDER BY lead_id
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

                records = cursor.fetchall()

                frame = pd.DataFrame.from_records(
                    records,
                    columns=columns,
                    coerce_float=True
                )

                datasets[name] = frame

    for name in ["monthly", "channel_month"]:

        datasets[name]["month"] = pd.to_datetime(
            datasets[name]["month"]
        )

    return datasets

# Data Validation

def validate_datasets(datasets):

    expected_counts = {

        "channels": 10,

        "monthly": 36,

        "channel_month": 360,

        "leads": 15_000
    }

    for name, expected in expected_counts.items():

        if name not in datasets:

            raise ValueError(
                f"Missing dataset: {name}"
            )

        actual = len(datasets[name])

        if actual != expected:

            raise ValueError(
                f"{name}: expected {expected}, "
                f"received {actual}"
            )

    if datasets["leads"]["lead_id"].duplicated().any():

        raise ValueError(
            "Duplicate leads detected."
        )

    if datasets["monthly"]["month"].duplicated().any():

        raise ValueError(
            "Duplicate months detected."
        )

    if datasets["channel_month"].duplicated(
        ["month", "channel_id"]
    ).any():

        raise ValueError(
            "Duplicate channel-month records."
        )

    if datasets["channels"]["channel_id"].duplicated().any():

        raise ValueError(
            "Duplicate marketing channels."
        )

    monthly = datasets["monthly"]

    if not monthly["month"].is_monotonic_increasing:

        raise ValueError(
            "Monthly data must be chronological."
        )

    expected_months = pd.date_range(
        "2023-01-01",
        "2025-12-01",
        freq="MS"
    )

    if not pd.DatetimeIndex(
        monthly["month"]
    ).equals(expected_months):

        if list(monthly["month"]) != list(expected_months):

            raise ValueError(
                "Missing or unexpected calendar months."
            )

    print("EDA dataset validation: PASS")

# Descriptive Statistics

def calculate_descriptive_statistics(monthly):

    columns = [

        "spend_usd",

        "new_leads",

        "new_customers",

        "invoiced_usd",

        "collected_usd",

        "unpaid_usd",

        "active_end",

        "mrr_usd"
    ]

    data = monthly[columns]

    statistics = data.describe().T

    statistics["median"] = data.median()

    statistics["variance"] = data.var()

    statistics["skewness"] = data.skew()

    statistics["kurtosis"] = data.kurt()

    statistics["coefficient_variation_pct"] = (

        data.std()

        / data.mean().replace(0, float("nan"))

        * 100
    )

    statistics.index.name = "metric"

    return statistics.round(4).reset_index()

# Marketing Investment analysis

def analyze_channels(channels):

    result = channels.copy()

    total_spend = result["spend_usd"].sum()

    total_collected = result["collected_usd"].sum()

    if total_spend <= 0 or total_collected <= 0:

        raise ValueError(
            "Expected positive spend and collections."
        )

    result["spend_share_pct"] = (

        result["spend_usd"]

        / total_spend

        * 100
    )

    result["collection_share_pct"] = (

        result["collected_usd"]

        / total_collected

        * 100
    )

    result["allocation_gap_pp"] = (

        result["collection_share_pct"]

        - result["spend_share_pct"]
    )

    result["spend_per_customer_usd"] = (

        result["spend_usd"]

        / result["customers"].replace(
            0,
            float("nan")
        )
    )

    result["collections_per_customer_usd"] = (

        result["collected_usd"]

        / result["customers"].replace(
            0,
            float("nan")
        )
    )

    result["review_category"] = "Monitor"

    result.loc[
        result["allocation_gap_pp"] > 5,
        "review_category"
    ] = "Investigate growth potential"

    result.loc[
        result["allocation_gap_pp"] < -5,
        "review_category"
    ] = "Review spending efficiency"

    result.loc[
        result["spend_usd"] == 0,
        "review_category"
    ] = "No recorded spend"

    return result.sort_values(
        "allocation_gap_pp",
        ascending=False
    ).round(4)

# Correlation analysis

def calculate_correlations(monthly):

    columns = [

        "spend_usd",

        "new_leads",

        "new_customers",

        "invoiced_usd",

        "collected_usd",

        "unpaid_usd",

        "active_end",

        "mrr_usd"
    ]

    return monthly[columns].corr(
        method="pearson"
    ).round(4)

# Outlier detection using IQR

def detect_iqr_outliers(series):

    q1 = series.quantile(0.25)

    q3 = series.quantile(0.75)

    iqr = q3 - q1

    lower_limit = q1 - 1.5 * iqr

    upper_limit = q3 + 1.5 * iqr

    return (

        series.notna()

        & (

            (series < lower_limit)

            | (series > upper_limit)
        )
    )


def analyze_monthly_changes(monthly):

    result = monthly.copy()

    result = result.sort_values("month")

    metrics = [

        "spend_usd",

        "new_leads",

        "new_customers",

        "collected_usd",

        "mrr_usd"
    ]

    for metric in metrics:

        change_column = f"{metric}_change"

        flag_column = f"{metric}_outlier"

        result[change_column] = result[metric].diff()

        result[flag_column] = detect_iqr_outliers(
            result[change_column]
        )

    flag_columns = [

        column

        for column in result.columns

        if column.endswith("_outlier")
    ]

    result["outlier_count"] = result[
        flag_columns
    ].sum(axis=1)

    result["requires_review"] = (
        result["outlier_count"] > 0
    )

    return result

# Seasonality analysis

def analyze_seasonality(monthly):

    data = monthly.copy()

    data["month_number"] = data["month"].dt.month

    result = (

        data.groupby("month_number")

        .agg(

            observations=("month", "count"),

            avg_spend_usd=("spend_usd", "mean"),

            avg_leads=("new_leads", "mean"),

            avg_customers=("new_customers", "mean"),

            avg_collected_usd=("collected_usd", "mean")
        )

        .reset_index()
    )

    result["month_name"] = pd.to_datetime(

        result["month_number"]
        .astype(str)
        .str.zfill(2),

        format="%m"

    ).dt.month_name()

    overall_average = data["new_leads"].mean()

    if overall_average <= 0:

        raise ValueError(
            "Average lead count must be positive."
        )

    result["lead_seasonality_index"] = (

        result["avg_leads"]

        / overall_average

        * 100
    )

    result["lead_rank"] = (

        result["avg_leads"]

        .rank(
            ascending=False,
            method="dense"
        )

        .astype(int)
    )

    return result.round(2)

# Device segmentation

def analyze_devices(leads):

    result = (

        leads.groupby(
            "device",
            dropna=False
        )

        .agg(

            leads=("lead_id", "size"),

            opportunities=("opportunity_id", "count"),

            customers=("customer_id", "count"),

            collected_usd=("collected_usd", "sum")
        )

        .reset_index()
    )

    result["conversion_pct"] = (

        result["customers"]

        / result["leads"]

        * 100
    )

    result["opportunity_pct"] = (

        result["opportunities"]

        / result["leads"]

        * 100
    )

    result["collections_per_lead_usd"] = (

        result["collected_usd"]

        / result["leads"]
    )

    result["lead_share_pct"] = (

        result["leads"]

        / result["leads"].sum()

        * 100
    )

    return result.sort_values(
        "conversion_pct",
        ascending=False
    ).round(2)

# Revenue and MRR trends

def plot_revenue(monthly):

    fig, ax = plt.subplots(
        figsize=(13, 6)
    )

    ax.plot(

        monthly["month"],

        monthly["collected_usd"],

        label="Collected revenue",

        color=COLORS["primary"],

        linewidth=2.5
    )

    ax.plot(

        monthly["month"],

        monthly["mrr_usd"],

        label="Monthly recurring revenue",

        color=COLORS["secondary"],

        linewidth=2.5
    )

    ax.plot(

        monthly["month"],

        monthly["rolling_3m_usd"],

        label="3-month rolling collections",

        color=COLORS["accent"],

        linestyle="--",

        linewidth=2
    )

    ax.set_title(
        "Monthly Revenue and Subscription Trends",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_ylabel("USD")

    ax.yaxis.set_major_formatter(
        StrMethodFormatter("${x:,.0f}")
    )

    ax.grid(
        alpha=0.25
    )

    ax.legend()

    fig.autofmt_xdate()

    fig.tight_layout()

    fig.savefig(
        CHART_DIR / "01_revenue_trends.png",
        dpi=180,
        bbox_inches="tight"
    )

    plt.close(fig)

# Marketing investment gap

def plot_channel_gap(channels):

    data = channels.sort_values(
        "allocation_gap_pp"
    )

    colors = [

        COLORS["dark"]

        if spend == 0

        else COLORS["positive"]

        if gap >= 0

        else COLORS["negative"]

        for gap, spend in zip(

            data["allocation_gap_pp"],

            data["spend_usd"]
        )
    ]

    fig, ax = plt.subplots(
        figsize=(12, 7)
    )

    bars = ax.barh(

        data["channel"],

        data["allocation_gap_pp"],

        color=colors
    )

    ax.axvline(
        0,
        color=COLORS["dark"],
        linewidth=1
    )

    ax.bar_label(
        bars,
        fmt="%.2f",
        padding=5
    )

    ax.margins(x=0.18)

    ax.set_title(
        "Collection Share Minus Marketing Spend Share",
        fontsize=15,
        fontweight="bold"
    )

    ax.set_xlabel(
        "Percentage points"
    )

    ax.grid(
        axis="x",
        alpha=0.2
    )

    fig.tight_layout()

    fig.savefig(
        CHART_DIR / "02_channel_allocation_gap.png",
        dpi=180,
        bbox_inches="tight"
    )

    plt.close(fig)

# Marketing spend and lead generation

def plot_spend_vs_leads(monthly):

    correlation = monthly["spend_usd"].corr(
        monthly["new_leads"]
    )

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    ax.scatter(

        monthly["spend_usd"],

        monthly["new_leads"],

        color=COLORS["primary"],

        alpha=0.8,

        s=80
    )

    ax.set_title(

        f"Marketing Spend and Lead Generation "
        f"(r = {correlation:.3f})",

        fontsize=15,

        fontweight="bold"
    )

    ax.set_xlabel("Monthly marketing spend")

    ax.set_ylabel("New leads")

    ax.xaxis.set_major_formatter(
        StrMethodFormatter("${x:,.0f}")
    )

    ax.grid(alpha=0.25)

    fig.tight_layout()

    fig.savefig(
        CHART_DIR / "03_spend_vs_leads.png",
        dpi=180,
        bbox_inches="tight"
    )

    plt.close(fig)

# Device conversion

def plot_device_conversion(devices):

    fig, ax = plt.subplots(
        figsize=(9, 5)
    )

    bars = ax.bar(

        devices["device"],

        devices["conversion_pct"],

        color=COLORS["secondary"],

        width=0.55
    )

    ax.bar_label(
        bars,
        fmt="%.2f%%",
        padding=5
    )

    ax.set_title(
        "Lead-to-Customer Conversion by Device",
        fontsize=15,
        fontweight="bold"
    )

    ax.set_ylabel("Conversion rate (%)")

    ax.margins(y=0.2)

    ax.grid(
        axis="y",
        alpha=0.2
    )

    fig.tight_layout()

    fig.savefig(
        CHART_DIR / "04_device_conversion.png",
        dpi=180,
        bbox_inches="tight"
    )

    plt.close(fig)

# Seasonality

def plot_seasonality(seasonality):

    data = seasonality.sort_values(
        "month_number"
    )

    fig, ax = plt.subplots(
        figsize=(12, 6)
    )

    colors = [

        COLORS["positive"]

        if value >= 100

        else COLORS["accent"]

        for value in data["lead_seasonality_index"]
    ]

    bars = ax.bar(

        data["month_name"].str[:3],

        data["lead_seasonality_index"],

        color=colors
    )

    ax.axhline(

        100,

        color=COLORS["dark"],

        linestyle="--",

        label="Average = 100"
    )

    ax.bar_label(
        bars,
        fmt="%.1f",
        padding=4
    )

    ax.margins(y=0.18)

    ax.set_title(
        "Monthly Lead Seasonality Index",
        fontsize=15,
        fontweight="bold"
    )

    ax.set_ylabel("Seasonality index")

    ax.legend()

    fig.tight_layout()

    fig.savefig(
        CHART_DIR / "05_lead_seasonality.png",
        dpi=180,
        bbox_inches="tight"
    )

    plt.close(fig)

# Correlation heatmap

def plot_correlation_heatmap(correlation):

    fig, ax = plt.subplots(
        figsize=(11, 9)
    )

    image = ax.imshow(

        correlation.to_numpy(),

        cmap="RdBu_r",

        vmin=-1,

        vmax=1
    )

    labels = [

        column.replace("_", " ").title()

        for column in correlation.columns
    ]

    ax.set_xticks(
        range(len(labels)),
        labels=labels,
        rotation=45,
        ha="right"
    )

    ax.set_yticks(
        range(len(labels)),
        labels=labels
    )

    for row in range(len(labels)):

        for column in range(len(labels)):

            value = correlation.iloc[row, column]

            text_color = (

                "white"

                if abs(value) > 0.6

                else "black"
            )

            ax.text(

                column,

                row,

                f"{value:.2f}",

                ha="center",

                va="center",

                color=text_color
            )

    fig.colorbar(
        image,
        ax=ax,
        shrink=0.8
    )

    ax.set_title(
        "Marketing and Revenue Correlation Matrix",
        fontsize=15,
        fontweight="bold",
        pad=20
    )

    fig.tight_layout()

    fig.savefig(
        CHART_DIR / "06_correlation_heatmap.png",
        dpi=180,
        bbox_inches="tight"
    )

    plt.close(fig)

# Build the execution pipeline

def main():

    print("=" * 75)

    print("IM CLOUD TECHNOLOGIES")

    print("EXPLORATORY DATA ANALYSIS")

    print("=" * 75)

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    CHART_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("\nLoading PostgreSQL datasets...")

    datasets = load_datasets()

    for name, frame in datasets.items():

        print(
            f"{name:<30} {len(frame):>10,}"
        )

    validate_datasets(datasets)

    monthly = datasets["monthly"]

    print("\nCalculating descriptive statistics...")

    statistics = calculate_descriptive_statistics(
        monthly
    )

    print("Analyzing marketing channels...")

    channels = analyze_channels(
        datasets["channels"]
    )

    print("Calculating correlations...")

    correlations = calculate_correlations(
        monthly
    )

    print("Analyzing monthly changes...")

    monthly_changes = analyze_monthly_changes(
        monthly
    )

    print("Analyzing seasonality...")

    seasonality = analyze_seasonality(
        monthly
    )

    print("Analyzing customer devices...")

    devices = analyze_devices(
        datasets["leads"]
    )

    outliers = monthly_changes.loc[
        monthly_changes["requires_review"]
    ].copy()

    reports = {

        "descriptive_statistics": statistics,

        "channel_analysis": channels,

        "correlation_matrix":
            correlations.rename_axis(
                "metric"
            ).reset_index(),

        "monthly_changes": monthly_changes,

        "outlier_review": outliers,

        "seasonality_analysis": seasonality,

        "device_analysis": devices
    }

    print("\nSaving analytical reports...")

    for name, frame in reports.items():

        output_file = REPORT_DIR / f"{name}.csv"

        frame.to_csv(
            output_file,
            index=False
        )

        print(
            f"{name:<35} {len(frame):>6} rows"
        )

    print("\nGenerating charts...")

    plot_revenue(monthly)

    plot_channel_gap(channels)

    plot_spend_vs_leads(monthly)

    plot_device_conversion(devices)

    plot_seasonality(seasonality)

    plot_correlation_heatmap(correlations)

    print("\nCHANNEL PERFORMANCE")

    print(

        channels[

            [

                "channel",

                "spend_share_pct",

                "collection_share_pct",

                "allocation_gap_pp",

                "review_category"
            ]

        ].round(2).to_string(index=False)
    )

    print("\nDEVICE CONVERSION")

    print(

        devices[

            [

                "device",

                "leads",

                "customers",

                "conversion_pct"
            ]

        ].to_string(index=False)
    )

    print("\nTOP SEASONAL MONTHS")

    print(

        seasonality.nsmallest(

            3,

            "lead_rank"

        )[

            [

                "month_name",

                "avg_leads",

                "lead_seasonality_index"
            ]

        ].to_string(index=False)
    )

    print("\nSUMMARY")

    print(

        "Spend and lead correlation:",

        correlations.loc[
            "spend_usd",
            "new_leads"
        ]
    )

    print(
        "Months requiring review:",
        len(outliers)
    )

    print(
        "CSV reports generated:",
        len(reports)
    )

    print("Charts generated: 6")

    print("Report directory:", REPORT_DIR)

    print("\nEDA PIPELINE COMPLETED")


if __name__ == "__main__":

    main()