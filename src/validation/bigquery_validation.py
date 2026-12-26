"""
Validate exported BigQuery GA4 analytical datasets.
"""

import numpy as np
import pandas as pd

from config.paths import (
    BIGQUERY_DIR,
    VALIDATION_DIR
)


# ==========================================
# 01. Source control totals
# ==========================================

EXPECTED_EVENTS = 4_295_584

EXPECTED_PURCHASES = 5_692

EXPECTED_REVENUE = 362_165.00

EXPECTED_SESSION_STARTS = 354_970

EXPECTED_DAYS = 92


# ==========================================
# 02. Load exported datasets
# ==========================================

def load_bigquery_reports():

    files = {

        "daily": "daily_session_analytics.csv",

        "acquisition": "acquisition_performance.csv",

        "monthly": "monthly_revenue.csv",

        "device": "device_performance.csv",

        "product": "product_performance.csv",

        "funnel": "sequential_funnel.csv"

    }

    reports = {}

    for name, filename in files.items():

        path = BIGQUERY_DIR / filename

        if not path.is_file():

            raise FileNotFoundError(
                f"Missing report: {path}"
            )

        reports[name] = pd.read_csv(path)

        if reports[name].empty:

            raise ValueError(
                f"Empty report: {filename}"
            )

    return reports


# ==========================================
# 03. Reconciliation checks
# ==========================================

def validate_bigquery_reports(reports):

    results = []

    def check(
        name,
        actual,
        expected,
        tolerance=0
    ):

        passed = np.isclose(

            actual,
            expected,

            atol=tolerance,
            rtol=0

        )

        results.append({

            "check_name": name,

            "actual": actual,

            "expected": expected,

            "difference": round(
                float(actual - expected),
                4
            ),

            "status": "PASS" if passed else "FAIL"

        })

    daily = reports["daily"]

    monthly = reports["monthly"]

    funnel = reports["funnel"].sort_values(
        "step"
    )

    # --------------------------------------
    # Dataset coverage
    # --------------------------------------

    dates = pd.to_datetime(
        daily["activity_date"],
        errors="raise"
    )

    expected_dates = pd.date_range(
        "2020-11-01",
        "2021-01-31"
    )

    check(
        "Daily record count",
        len(daily),
        EXPECTED_DAYS
    )

    check(
        "Distinct reporting days",
        dates.nunique(),
        EXPECTED_DAYS
    )

    check(
        "Missing reporting days",
        len(expected_dates.difference(dates)),
        0
    )

    check(
        "Monthly record count",
        len(monthly),
        3
    )

    # --------------------------------------
    # Event and revenue reconciliation
    # --------------------------------------

    for name in [

        "daily",
        "monthly",
        "acquisition",
        "device"

    ]:

        df = reports[name]

        check(
            f"{name}: total events",
            df["total_events"].sum(),
            EXPECTED_EVENTS
        )

        check(
            f"{name}: purchase events",
            df["purchase_events"].sum(),
            EXPECTED_PURCHASES
        )

        check(
            f"{name}: revenue",
            round(df["revenue_usd"].sum(), 2),
            EXPECTED_REVENUE,
            tolerance=0.01
        )

    # --------------------------------------
    # Session start reconciliation
    # --------------------------------------

    for name in [

        "monthly",
        "acquisition",
        "device"

    ]:

        check(

            f"{name}: session starts",

            reports[name][
                "session_start_events"
            ].sum(),

            EXPECTED_SESSION_STARTS

        )

    # --------------------------------------
    # Funnel reconciliation
    # --------------------------------------

    check(
        "Funnel stage count",
        len(funnel),
        4
    )

    check(
        "Funnel sequence",
        int(
            funnel["step"].tolist()
            == [1, 2, 3, 4]
        ),
        1
    )

    check(
        "Funnel monotonicity",
        int(
            funnel["sessions"]
            .is_monotonic_decreasing
        ),
        1
    )

    check(
        "Negative funnel counts",
        int((funnel["sessions"] < 0).sum()),
        0
    )

    check(

        "Funnel loss reconciliation",

        funnel["abandoned_sessions"].sum(),

        (
            funnel["sessions"].iloc[0]
            - funnel["sessions"].iloc[-1]
        )

    )

    return pd.DataFrame(results)


# ==========================================
# 04. Execute validation
# ==========================================

def main():

    reports = load_bigquery_reports()

    results = validate_bigquery_reports(
        reports
    )

    output_dir = (
        VALIDATION_DIR / "bigquery"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    results.to_csv(

        output_dir / "reconciliation_report.csv",

        index=False

    )

    print("=" * 75)

    print("BIGQUERY DATA VALIDATION")

    print("=" * 75)

    for name, df in reports.items():

        print(
            f"{name:<20} {len(df):>10,} records"
        )

    print("\nRECONCILIATION RESULTS\n")

    print(
        results.to_string(index=False)
    )

    passed = int(
        (results["status"] == "PASS").sum()
    )

    failed = len(results) - passed

    print(f"\nTotal checks: {len(results)}")

    print(f"Passed: {passed}")

    print(f"Failed: {failed}")

    product_revenue = reports["product"][
        "item_revenue_usd"
    ].sum()

    print(
        f"\nProduct-level revenue: "
        f"${product_revenue:,.2f}"
    )

    print(
        f"Transaction-level revenue: "
        f"${EXPECTED_REVENUE:,.2f}"
    )

    print(
        f"Revenue difference for review: "
        f"${EXPECTED_REVENUE - product_revenue:,.2f}"
    )

    if failed:

        raise ValueError(
            "BigQuery reconciliation failed."
        )

    print("\nBIGQUERY RECONCILIATION PASSED")


if __name__ == "__main__":

    main()