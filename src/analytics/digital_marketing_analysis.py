# Configuration and database extraction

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

    / "digital_marketing"
)

CHART_DIR = REPORT_DIR / "charts"


QUERIES = {

    "email": """

        SELECT *

        FROM analytics.v_email_performance

        ORDER BY sent_at
    """,

    "seo": """

        SELECT *

        FROM analytics.v_seo_keywords

        ORDER BY keyword_id
    """,

    "seo_monthly": """

        SELECT *

        FROM analytics.v_seo_monthly

        ORDER BY month
    """,

    "social": """

        SELECT *

        FROM analytics.v_social_performance

        ORDER BY platform, content_format
    """,

    "competitors": """

        SELECT *

        FROM analytics.v_competitor_monthly

        ORDER BY competitor_id, month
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

    for name in ["seo_monthly", "competitors"]:

        datasets[name]["month"] = pd.to_datetime(

            datasets[name]["month"]
        )

    datasets["email"]["sent_at"] = pd.to_datetime(

        datasets["email"]["sent_at"]
    )

    return datasets

# Validate digital marketing data

def validate_datasets(datasets):

    expected = {

        "email": 100,

        "seo": 500,

        "seo_monthly": 36,

        "social": 12,

        "competitors": 360
    }

    for name, count in expected.items():

        if name not in datasets:

            raise ValueError(
                f"Missing dataset: {name}"
            )

        if len(datasets[name]) != count:

            raise ValueError(
                f"Unexpected record count: {name}"
            )

    email = datasets["email"]

    if (email["delivered"] > email["sent"]).any():

        raise ValueError(
            "Delivered emails exceed sent emails."
        )

    if (email["opened"] > email["delivered"]).any():

        raise ValueError(
            "Opened emails exceed deliveries."
        )

    if (email["clicked"] > email["opened"]).any():

        raise ValueError(
            "Clicks exceed opens in simulated email data."
        )

    seo = datasets["seo"]

    if (seo["clicks"] > seo["impressions"]).any():

        raise ValueError(
            "SEO clicks exceed impressions."
        )

    for metric in ["impressions", "clicks"]:

        if seo[metric].sum() != (

            datasets["seo_monthly"][metric].sum()
        ):

            raise ValueError(
                f"SEO reconciliation failed: {metric}"
            )

    social = datasets["social"]

    if social["posts"].sum() != 4980:

        raise ValueError(
            "Social post reconciliation failed."
        )

    competitors = datasets["competitors"]

    if competitors.duplicated(

        ["competitor_id", "month"]

    ).any():

        raise ValueError(
            "Duplicate competitor-month records."
        )

    return True

# Email marketing analysis

def calculate_rate(numerator, denominator):

    if denominator == 0:

        return float("nan")

    return numerator / denominator * 100


def analyze_email(email):

    sent = email["sent"].sum()

    delivered = email["delivered"].sum()

    opened = email["opened"].sum()

    clicked = email["clicked"].sum()

    summary = pd.DataFrame([{

        "campaigns": len(email),

        "sent": sent,

        "delivered": delivered,

        "opened": opened,

        "clicked": clicked,

        "undelivered": sent - delivered,

        "delivery_rate_pct": calculate_rate(

            delivered,

            sent
        ),

        "open_rate_pct": calculate_rate(

            opened,

            delivered
        ),

        "ctr_pct": calculate_rate(

            clicked,

            delivered
        ),

        "ctor_pct": calculate_rate(

            clicked,

            opened
        )
    }])

    campaigns = email.copy()

    campaigns["ctr_rank"] = (

        campaigns["ctr_pct"]

        .rank(

            ascending=False,

            method="dense"
        )
    )

    campaigns["ctr_gap_pp"] = (

        campaigns["ctr_pct"]

        - summary.iloc[0]["ctr_pct"]
    )

    campaigns["review_category"] = "Typical"

    upper = campaigns["ctr_pct"].quantile(0.75)

    lower = campaigns["ctr_pct"].quantile(0.25)

    campaigns.loc[

        campaigns["ctr_pct"] > upper,

        "review_category"

    ] = "High performing"

    campaigns.loc[

        campaigns["ctr_pct"] < lower,

        "review_category"

    ] = "Needs review"

    return summary, campaigns.sort_values(

        "ctr_pct",

        ascending=False
    )

# SEO opportunity identification

def analyze_seo(seo):

    result = seo.copy()

    overall_ctr = calculate_rate(

        result["clicks"].sum(),

        result["impressions"].sum()
    )

    high_visibility = result[

        "impressions"

    ].quantile(0.75)

    result["high_visibility"] = (

        result["impressions"] >= high_visibility
    )

    result["below_average_ctr"] = (

        result["ctr_pct"] < overall_ctr
    )

    result["seo_category"] = "Monitor"

    result.loc[

        result["weighted_position"].between(1, 10),

        "seo_category"

    ] = "Maintain visibility"

    result.loc[

        result["weighted_position"].between(

            10,

            20,

            inclusive="right"
        ),

        "seo_category"

    ] = "Ranking opportunity"

    result.loc[

        result["high_visibility"]

        & result["below_average_ctr"],

        "seo_category"

    ] = "Investigate CTR"

    result["target_ctr_pct"] = overall_ctr

    result["potential_additional_clicks"] = (

        result["impressions"]

        * overall_ctr / 100

        - result["clicks"]

    ).clip(lower=0)

    return result.sort_values(

        "potential_additional_clicks",

        ascending=False
    )

# Social media platform analysis

def analyze_social(social):

    result = (

        social.groupby("platform")

        .agg(

            posts=("posts", "sum"),

            impressions=("impressions", "sum"),

            engagements=("engagements", "sum")
        )

        .reset_index()
    )

    result["engagement_rate_pct"] = (

        result["engagements"]

        / result["impressions"].replace(

            0,

            float("nan")
        )

        * 100
    )

    result["engagements_per_post"] = (

        result["engagements"]

        / result["posts"].replace(

            0,

            float("nan")
        )
    )

    result["impressions_per_post"] = (

        result["impressions"]

        / result["posts"].replace(

            0,

            float("nan")
        )
    )

    result["engagement_rank"] = (

        result["engagement_rate_pct"]

        .rank(

            ascending=False,

            method="dense"
        )
    )

    return result.sort_values(

        "engagement_rank"
    )

# Content format recommendations

def analyze_content_formats(social):

    result = social.copy()

    result["platform_format_rank"] = (

        result.groupby("platform")

        ["engagement_rate_pct"]

        .rank(

            ascending=False,

            method="dense"
        )
    )

    platform_totals = (

        result.groupby("platform")

        [["impressions", "engagements"]]

        .transform("sum")
    )

    result["platform_benchmark_pct"] = (

        platform_totals["engagements"]

        / platform_totals["impressions"].replace(

            0,

            float("nan")
        )

        * 100
    )

    result["engagement_gap_pp"] = (

        result["engagement_rate_pct"]

        - result["platform_benchmark_pct"]
    )

    result["recommendation"] = "Monitor"

    result.loc[

        result["engagement_gap_pp"] > 0,

        "recommendation"

    ] = "Test increased publishing"

    result.loc[

        result["engagement_gap_pp"] < 0,

        "recommendation"

    ] = "Review content strategy"

    return result.sort_values([

        "platform",

        "platform_format_rank"
    ])

# Competitor intelligence

def analyze_competitors(competitors):

    data = competitors.sort_values([

        "competitor_id",

        "month"
    ]).copy()

    data["coverage_pct"] = (

        data["observed_days"]

        / data["month"].dt.days_in_month

        * 100
    )

    data["growth_3m_pct"] = (

        data.groupby("competitor_id")

        ["avg_daily_visits"]

        .pct_change(

            periods=3,

            fill_method=None
        )

        * 100
    )

    data["growth_12m_pct"] = (

        data.groupby("competitor_id")

        ["avg_daily_visits"]

        .pct_change(

            periods=12,

            fill_method=None
        )

        * 100
    )

    latest_month = data["month"].max()

    latest = data.loc[

        data["month"] == latest_month

    ].copy()

    latest["market_signal"] = "Monitor"

    latest.loc[

        latest["growth_3m_pct"] >= 10,

        "market_signal"

    ] = "Investigate competitor growth"

    latest.loc[

        latest["growth_3m_pct"] <= -10,

        "market_signal"

    ] = "Investigate declining traffic"

    latest.loc[

        latest["coverage_pct"] < 90,

        "market_signal"

    ] = "Review data coverage"

    return data, latest.sort_values(

        "traffic_rank"
    )

# Chart 1 — Email conversion funnel

def plot_email_funnel(summary):

    row = summary.iloc[0]

    stages = [

        "Sent",

        "Delivered",

        "Opened",

        "Clicked"
    ]

    counts = [

        row["sent"],

        row["delivered"],

        row["opened"],

        row["clicked"]
    ]

    fig, ax = plt.subplots(figsize=(11, 6))

    bars = ax.barh(

        stages,

        counts,

        color=[

            "#1E3A8A",

            "#2563EB",

            "#0891B2",

            "#0D9488"
        ]
    )

    ax.invert_yaxis()

    ax.bar_label(

        bars,

        labels=[

            f"{value:,.0f}"

            for value in counts
        ],

        padding=5
    )

    ax.margins(x=0.15)

    ax.set_title(

        "Email Marketing Funnel",

        fontsize=16,

        fontweight="bold"
    )

    ax.set_xlabel("Email interactions")

    ax.grid(axis="x", alpha=0.2)

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "01_email_funnel.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Chart 2 — SEO trends

def plot_seo_trends(monthly):

    fig, axes = plt.subplots(

        2,

        1,

        figsize=(13, 9),

        sharex=True
    )

    axes[0].plot(

        monthly["month"],

        monthly["impressions"],

        color="#2563EB",

        linewidth=2.5
    )

    axes[0].set_ylabel("Impressions")

    axes[0].set_title(

        "Monthly Search Visibility and Clicks",

        fontsize=16,

        fontweight="bold"
    )

    axes[1].plot(

        monthly["month"],

        monthly["clicks"],

        color="#0D9488",

        linewidth=2.5
    )

    axes[1].set_ylabel("Clicks")

    for axis in axes:

        axis.grid(alpha=0.2)

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "02_seo_trends.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Chart 3 — Social media performance

def plot_social_performance(platforms):

    fig, ax = plt.subplots(figsize=(11, 6))

    bars = ax.bar(

        platforms["platform"],

        platforms["engagement_rate_pct"],

        color="#0891B2",

        width=0.6
    )

    ax.bar_label(

        bars,

        fmt="%.2f%%",

        padding=5
    )

    ax.margins(y=0.20)

    ax.set_title(

        "Social Media Engagement by Platform",

        fontsize=15,

        fontweight="bold"
    )

    ax.set_ylabel("Engagement rate (%)")

    ax.grid(axis="y", alpha=0.2)

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "03_social_engagement.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Chart 4 — Competitor traffic share

def plot_competitors(latest):

    data = latest.sort_values(

        "tracked_traffic_share_pct"
    )

    fig, ax = plt.subplots(figsize=(12, 7))

    bars = ax.barh(

        data["competitor"],

        data["tracked_traffic_share_pct"],

        color="#2563EB"
    )

    ax.bar_label(

        bars,

        fmt="%.2f%%",

        padding=5
    )

    ax.margins(x=0.2)

    ax.set_title(

        "Latest Traffic Share Among Tracked Competitors",

        fontsize=15,

        fontweight="bold"
    )

    ax.set_xlabel("Tracked traffic share (%)")

    ax.grid(axis="x", alpha=0.2)

    fig.tight_layout()

    fig.savefig(

        CHART_DIR / "04_competitor_share.png",

        dpi=180,

        bbox_inches="tight"
    )

    plt.close(fig)

# Main execution pipeline

def main():

    print("=" * 75)

    print("IM CLOUD TECHNOLOGIES")

    print("DIGITAL MARKETING AND COMPETITIVE INTELLIGENCE")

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

    validate_datasets(datasets)

    print("\nDigital marketing validation: PASS")

    email_summary, email_campaigns = analyze_email(

        datasets["email"]
    )

    seo = analyze_seo(

        datasets["seo"]
    )

    seo_monthly = datasets["seo_monthly"]

    platforms = analyze_social(

        datasets["social"]
    )

    formats = analyze_content_formats(

        datasets["social"]
    )

    competitors, latest = analyze_competitors(

        datasets["competitors"]
    )

    reports = {

        "email_summary": email_summary,

        "email_campaign_performance": email_campaigns,

        "seo_keyword_opportunities": seo,

        "seo_monthly_trends": seo_monthly,

        "social_platform_performance": platforms,

        "content_format_analysis": formats,

        "competitor_monthly_trends": competitors,

        "competitor_latest_benchmark": latest
    }

    for name, frame in reports.items():

        frame.to_csv(

            REPORT_DIR / f"{name}.csv",

            index=False,

            float_format="%.4f"
        )

    plot_email_funnel(email_summary)

    plot_seo_trends(seo_monthly)

    plot_social_performance(platforms)

    plot_competitors(latest)

    print("\nEMAIL PERFORMANCE")

    print(

        email_summary.T.to_string(

            header=False,

            float_format=lambda value: f"{value:,.2f}"
        )
    )

    print("\nSEO PERFORMANCE")

    print(

        f"Keywords: {len(seo):,}"
    )

    print(

        f"Impressions: {seo['impressions'].sum():,}"
    )

    print(

        f"Clicks: {seo['clicks'].sum():,}"
    )

    print(

        "Overall CTR:",

        round(

            calculate_rate(

                seo["clicks"].sum(),

                seo["impressions"].sum()
            ),

            2
        ),

        "%"
    )

    print("\nSEO CATEGORIES")

    print(

        seo["seo_category"].value_counts()
    )

    print("\nTOP FIVE SEO OPPORTUNITIES")

    print(

        seo[[

            "keyword",

            "impressions",

            "clicks",

            "ctr_pct",

            "potential_additional_clicks"

        ]].head(5).round(2).to_string(index=False)
    )

    print("\nSOCIAL MEDIA PERFORMANCE")

    print(

        platforms.round(2).to_string(index=False)
    )

    print("\nBEST CONTENT FORMATS")

    print(

        formats.loc[

            formats["platform_format_rank"] == 1,

            [

                "platform",

                "content_format",

                "posts",

                "engagement_rate_pct"
            ]

        ].round(2).to_string(index=False)
    )

    print("\nCOMPETITOR BENCHMARK")

    print(

        latest[[

            "competitor",

            "traffic_rank",

            "tracked_traffic_share_pct",

            "growth_3m_pct",

            "market_signal"

        ]].round({

            "tracked_traffic_share_pct": 2,

            "growth_3m_pct": 2

        }).to_string(index=False)
    )

    print("\nSUMMARY")

    print(f"Reports generated: {len(reports)}")

    print("Charts generated: 4")

    print("Report directory:", REPORT_DIR)

    print("\nDIGITAL MARKETING ANALYSIS COMPLETED")


if __name__ == "__main__":

    main()