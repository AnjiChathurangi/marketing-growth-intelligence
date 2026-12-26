"""
GA4 traffic acquisition analysis.

Source: Google Merchandise Store demo property.
Period: 2026-11-27 to 2026-12-24.
"""

import numpy as np
import pandas as pd

from config.paths import (
    GA4_DIR,
    ANALYTICS_REPORT_DIR
)


TRAFFIC_FILE = (
    GA4_DIR / "traffic_acquisition.csv"
)

TOTALS_FILE = (
    GA4_DIR / "traffic_acquisition_totals.csv"
)

# ==========================================
# 01. Load GA4 datasets
# ==========================================

def load_ga4_data():

    """Load GA4 channel data and reported totals."""

    traffic = pd.read_csv(TRAFFIC_FILE)

    totals = pd.read_csv(
        TOTALS_FILE,
        parse_dates=[
            "start_date",
            "end_date"
        ]
    )

    if len(totals) != 1:

        raise ValueError(
            "Expected exactly one GA4 totals record."
        )

    return traffic, totals.iloc[0]


# ==========================================
# 02. Validate channel data
# ==========================================

def validate_traffic_data(
    traffic: pd.DataFrame
) -> None:

    """Validate GA4 traffic records."""

    required_columns = {

        "channel",
        "sessions",
        "engaged_sessions",
        "engagement_rate_pct",
        "avg_engagement_seconds",
        "online_session_events",
        "event_count",
        "key_events",
        "session_key_event_rate_pct",
        "total_revenue"

    }

    missing_columns = (
        required_columns - set(traffic.columns)
    )

    if missing_columns:

        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    if traffic.empty:

        raise ValueError(
            "Traffic dataset is empty."
        )

    if traffic.isna().any().any():

        raise ValueError(
            "Missing values detected."
        )

    if traffic["channel"].duplicated().any():

        raise ValueError(
            "Duplicate marketing channels detected."
        )

    numeric_columns = list(
        required_columns - {"channel"}
    )

    if not all(
        pd.api.types.is_numeric_dtype(traffic[col])
        for col in numeric_columns
    ):

        raise ValueError(
            "Non-numeric metric detected."
        )

    if not np.isfinite(
        traffic[numeric_columns].to_numpy()
    ).all():

        raise ValueError(
            "Non-finite metrics detected."
        )

    if (
        traffic[numeric_columns] < 0
    ).any().any():

        raise ValueError(
            "Negative values detected."
        )

    if (
        traffic["engaged_sessions"]
        > traffic["sessions"]
    ).any():

        raise ValueError(
            "Engaged sessions exceed total sessions."
        )

    percentage_columns = [

        "engagement_rate_pct",
        "session_key_event_rate_pct"

    ]

    for column in percentage_columns:

        if not traffic[column].between(
            0, 100
        ).all():

            raise ValueError(
                f"Invalid percentage in {column}"
            )


# ==========================================
# 03. Calculate marketing KPIs
# ==========================================

def calculate_channel_kpis(
    traffic: pd.DataFrame,
    totals: pd.Series
) -> pd.DataFrame:

    """Calculate channel-level marketing KPIs."""

    validate_traffic_data(traffic)

    df = traffic.copy()

    if (
        totals["sessions"] <= 0
        or totals["total_revenue"] <= 0
    ):

        raise ValueError(
            "Positive session and revenue totals required."
        )

    # Traffic contribution

    df["traffic_share_pct"] = (

        df["sessions"]
        / totals["sessions"]
        * 100

    ).round(2)

    # Revenue contribution

    df["revenue_share_pct"] = (

        df["total_revenue"]
        / totals["total_revenue"]
        * 100

    ).round(2)

    # Revenue per session

    session_denominator = (

        df["sessions"].replace(0, np.nan)

    )

    revenue_per_session = (

        df["total_revenue"]
        / session_denominator

    )

    df["revenue_per_session"] = (
        revenue_per_session.round(2)
    )

    # Bounce rate

    df["bounce_rate_pct"] = (

        100 - df["engagement_rate_pct"]

    ).round(2)

    # Revenue share versus traffic share

    df["revenue_share_gap_pp"] = (

        (
            df["total_revenue"]
            / totals["total_revenue"]
        )

        -

        (
            df["sessions"]
            / totals["sessions"]
        )

    ).mul(100).round(2)

    # Website revenue benchmark

    benchmark = (

        totals["total_revenue"]
        / totals["sessions"]

    )

    # Relative revenue efficiency

    df["revenue_efficiency_index"] = (

        revenue_per_session / benchmark

    ).round(2)

    return df


# ==========================================
# 04. Reconcile reported totals
# ==========================================

def reconcile_ga4_totals(
    traffic: pd.DataFrame,
    totals: pd.Series
) -> pd.DataFrame:

    """Compare channel sums with GA4 totals."""

    metrics = [

        "sessions",
        "engaged_sessions",
        "event_count",
        "key_events",
        "total_revenue"

    ]

    results = []

    for metric in metrics:

        reported_total = totals[metric]

        channel_total = traffic[metric].sum()

        difference = round(
            float(reported_total - channel_total),
            2
        )

        status = (

            "PASS"

            if np.isclose(
                reported_total,
                channel_total,
                atol=0.001,
                rtol=0
            )

            else "REVIEW"

        )

        results.append({

            "metric": metric,

            "reported_total": reported_total,

            "channel_total": round(
                float(channel_total), 2
            ),

            "difference": difference,

            "status": status

        })

    return pd.DataFrame(results)


# ==========================================
# 05. Execute analysis
# ==========================================

def main():

    """Execute complete GA4 traffic analysis."""

    traffic, totals = load_ga4_data()

    analysis = calculate_channel_kpis(
        traffic,
        totals
    )

    reconciliation = reconcile_ga4_totals(
        traffic,
        totals
    )

    output_dir = (
        ANALYTICS_REPORT_DIR / "ga4"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    analysis.to_csv(

        output_dir / "channel_performance.csv",

        index=False

    )

    reconciliation.to_csv(

        output_dir / "traffic_reconciliation.csv",

        index=False

    )

    benchmark = (

        totals["total_revenue"]
        / totals["sessions"]

    )

    print("=" * 75)

    print("GA4 TRAFFIC ACQUISITION ANALYSIS")

    print("=" * 75)

    print(f"Channels analyzed: {len(analysis)}")

    print(f"Total sessions: {totals['sessions']:,}")

    print(
        f"Total revenue: "
        f"\${totals['total_revenue']:,.2f}"
    )

    print(
        f"Revenue per session: "
        f"\${benchmark:.2f}"
    )

    print("\nCHANNEL PERFORMANCE\n")

    display_columns = [

        "channel",
        "sessions",
        "engagement_rate_pct",
        "revenue_per_session",
        "revenue_efficiency_index"

    ]

    print(

        analysis[display_columns]

        .sort_values(
            "revenue_per_session",
            ascending=False
        )

        .to_string(index=False)

    )

    print("\nDATA RECONCILIATION\n")

    print(
        reconciliation.to_string(index=False)
    )

    print(
        f"\nReports exported to: {output_dir}"
    )


if __name__ == "__main__":

    main()


