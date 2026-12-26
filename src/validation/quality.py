"""
Enterprise marketing data quality pipeline.

Includes integrity validation, source extraction,
issue injection, cleansing and reconciliation.
"""

import pandas as pd

from config.paths import (

    SYNTHETIC_DIR,
    EXTRACTS_DIR,
    PROCESSED_DIR,
    VALIDATION_DIR,
    QUARANTINE_DIR

)


RAW = EXTRACTS_DIR / "simulation_v1"

CLEAN = PROCESSED_DIR / "clean_v1"

HOLD = QUARANTINE_DIR / "simulation_v1"

AUDIT = VALIDATION_DIR / "simulation_v1"


# ==========================================
# 01. Enterprise primary key definitions
# ==========================================

KEYS = {

    "marketing_channels":
        "channel_id",

    "services":
        "service_id",

    "sales_representatives":
        "rep_id",

    "companies":
        "company_id",

    "campaigns":
        "campaign_id",

    "marketing_budgets":
        "month channel_id",

    "campaign_daily_performance":
        "campaign_id date",

    "visitors":
        "visitor_id",

    "website_sessions":
        "session_id",

    "website_events":
        "event_id",

    "leads":
        "lead_id",

    "opportunities":
        "opportunity_id",

    "customers":
        "customer_id",

    "subscriptions":
        "subscription_id",

    "payments":
        "payment_id",

    "marketing_touchpoints":
        "touch_id",

    "email_campaigns":
        "email_id",

    "email_interactions":
        "email_id lead_id",

    "seo_keywords":
        "keyword_id",

    "seo_daily_performance":
        "date keyword_id",

    "social_media_posts":
        "post_id",

    "competitors":
        "competitor_id",

    "competitor_metrics":
        "competitor_id date",

    "experiments":
        "experiment_id",

    "experiment_assignments":
        "experiment_id visitor_id"

}


PARENT = {

    key: table

    for table, key in KEYS.items()

    if " " not in key

}

# ==========================================
# 02. Dataset loading
# ==========================================

def load(folder, name):

    """Load a Parquet dataset with a clean index."""

    return pd.read_parquet(

        folder / f"{name}.parquet"

    ).reset_index(drop=True)

# ==========================================
# 03. Enterprise integrity validation
# ==========================================

def integrity(folder):

    """Validate primary keys, foreign keys and payments."""

    ids = {

        key: load(folder, table)[key]

        for key, table in PARENT.items()

    }

    checks = []

    for name, key in KEYS.items():

        d = load(folder, name)

        # Primary key validation

        cols = key.split()

        bad = (

            d[cols].isna().any(axis=1)

            | d.duplicated(cols)

        )

        checks.append((

            name,

            "PK",

            int(bad.sum())

        ))

        # Foreign key validation

        for col in d.columns:

            if col not in PARENT or PARENT[col] == name:

                continue

            invalid = ~d[col].isin(
                ids[col]
            )

            # Direct traffic has no campaign

            if (

                col == "campaign_id"

                and name in (

                    "website_sessions",

                    "marketing_touchpoints"

                )

            ):

                invalid = (

                    d[col].isna()

                    != d.channel_id.eq(10)

                )

                invalid |= (

                    d[col].notna()

                    & ~d[col].isin(ids[col])

                )

            # Click-only touchpoints have no session

            if (

                col == "session_id"

                and name == "marketing_touchpoints"

            ):

                invalid = (

                    d[col].isna()

                    != d.kind.eq("click_only")

                )

                invalid |= (

                    d[col].notna()

                    & ~d[col].isin(ids[col])

                )

            checks.append((

                name,

                "FK " + col,

                int(invalid.sum())

            ))

        # Financial validation

        if name == "payments":

            expected = d.monthly_cents.where(

                ~d.failed,

                0

            )

            checks.append((

                name,

                "payment amount",

                int(
                    d.paid_cents.ne(expected).sum()
                )

            ))

    return pd.DataFrame(

        checks,

        columns=[

            "table",

            "rule",

            "violations"

        ]

    )

# ==========================================
# 04. Source data quality simulation
# ==========================================

def inject(name, df):

    """Introduce controlled source data issues."""

    d = df.copy()

    if name == "payments":

        d = pd.concat(

            [
                d,
                d.iloc[:25]
            ],

            ignore_index=True

        )

    elif name == "companies":

        d.loc[:39, "company_name"] = (

            "  "

            + d.loc[:39, "company_name"]

            + " "

        )

    elif name == "opportunities":

        d.loc[:19, "status"] = (

            d.loc[:19, "status"].str.upper()

        )

    elif name == "social_media_posts":

        d.loc[:11, "impressions"] = -1

        d.loc[12:19, "platform"] = None

    elif name == "competitor_metrics":

        d.loc[:9, "competitor_id"] = -1

    return d
# ==========================================
# 05. Data profiling and cleaning
# ==========================================

def clean(name, raw, rivals):

    """Remove duplicates, correct and quarantine."""

    duplicate = raw.duplicated()

    d = raw.loc[~duplicate].copy()

    reason = pd.Series(

        "",

        index=d.index

    )

    fixed = 0

    # --------------------------------------
    # Text normalization
    # --------------------------------------

    if name in (

        "companies",

        "opportunities"

    ):

        col = (

            "company_name"

            if name == "companies"

            else "status"

        )

        normalized = d[col].str.strip()

        if name == "opportunities":

            normalized = normalized.str.lower()

        fixed = int(

            d[col].ne(normalized).sum()

        )

        d[col] = normalized

    # --------------------------------------
    # Social media validation
    # --------------------------------------

    if name == "social_media_posts":

        reason.loc[

            d.impressions < 0

        ] = "negative_impressions"

        reason.loc[

            d.platform.isna()

        ] = "missing_platform"

    # --------------------------------------
    # Competitor validation
    # --------------------------------------

    if name == "competitor_metrics":

        reason.loc[

            ~d.competitor_id.isin(rivals)

        ] = "orphan_competitor"

    # --------------------------------------
    # Quarantine
    # --------------------------------------

    bad = reason.ne("")

    held = d.loc[bad].assign(

        reason=reason[bad]

    )

    good = d.loc[~bad]

    # --------------------------------------
    # Quality audit
    # --------------------------------------

    stats = {

        "table": name,

        "raw": len(raw),

        "duplicates": int(
            duplicate.sum()
        ),

        "corrected": fixed,

        "quarantined": len(held),

        "cleaned": len(good)

    }

    return good, held, stats

# ==========================================
# 06. Execute data quality pipeline
# ==========================================

def main():

    for folder in (

        RAW,

        CLEAN,

        HOLD,

        AUDIT

    ):

        folder.mkdir(

            parents=True,

            exist_ok=True

        )

    print("=" * 70)

    print("IM CLOUD TECHNOLOGIES")

    print("ENTERPRISE DATA QUALITY PIPELINE")

    print("=" * 70)

    # --------------------------------------
    # Validate original datasets
    # --------------------------------------

    print("\nValidating original datasets...")

    before = integrity(
        SYNTHETIC_DIR
    )

    before.to_csv(

        AUDIT / "source_checks.csv",

        index=False

    )

    if before.violations.any():

        raise ValueError(

            "Review source_checks.csv before injection"

        )

    print(
        f"Original integrity checks: {len(before)} PASS"
    )

    # --------------------------------------
    # Generate source extracts
    # --------------------------------------

    print("\nGenerating raw extracts...")

    for name in KEYS:

        raw = inject(

            name,

            load(SYNTHETIC_DIR, name)

        )

        raw.to_parquet(

            RAW / f"{name}.parquet",

            index=False

        )

    # --------------------------------------
    # Apply cleaning rules
    # --------------------------------------

    print("\nCleaning source datasets...")

    rivals = load(

        RAW,

        "competitors"

    ).competitor_id

    rows = []

    for name in KEYS:

        good, held, stats = clean(

            name,

            load(RAW, name),

            rivals

        )

        good.to_parquet(

            CLEAN / f"{name}.parquet",

            index=False

        )

        if name in (

            "social_media_posts",

            "competitor_metrics"

        ):

            held.to_parquet(

                HOLD / f"{name}.parquet",

                index=False

            )

        rows.append(stats)

    # --------------------------------------
    # Generate reconciliation report
    # --------------------------------------

    report = pd.DataFrame(

        rows

    ).set_index("table")

    report.to_csv(

        AUDIT / "quality_report.csv"

    )

    print("\nDATA QUALITY RESULTS\n")

    print(
        report.to_string()
    )

    # --------------------------------------
    # Validate cleaned datasets
    # --------------------------------------

    print("\nValidating cleaned datasets...")

    after = integrity(CLEAN)

    after.to_csv(

        AUDIT / "clean_checks.csv",

        index=False

    )

    print("\nSUMMARY")

    print(report.sum())

    print(
        f"\nChecks per pass: {len(after)}"
    )

    reconciled = report.raw.eq(

        report.cleaned

        + report.duplicates

        + report.quarantined

    ).all()

    if after.violations.any() or not reconciled:

        raise ValueError(

            "Review quality reports"

        )

    print("\nCLEAN DATA INTEGRITY: PASS")

    print("RECORD RECONCILIATION: PASS")

    print("DATA QUALITY PIPELINE COMPLETED")


if __name__ == "__main__":

    main()
