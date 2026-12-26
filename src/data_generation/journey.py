"""
Enterprise customer journey and CRM simulation.

Organization: IM Cloud Technologies
"""

import numpy as np
import pandas as pd

from config.paths import SYNTHETIC_DIR

from config.settings import (
    RANDOM_SEED,
    DATA_END_DATE
)


END = pd.Timestamp(
    DATA_END_DATE
) + pd.Timedelta(days=1)


# ==========================================
# 01. Helper functions
# ==========================================

def read(name):

    """Read a generated Parquet table."""

    return pd.read_parquet(
        SYNTHETIC_DIR / f"{name}.parquet"
    )


def number(df, key):

    """Generate sequential primary keys."""

    df = df.reset_index(drop=True)

    df.insert(
        0,
        key,
        np.arange(1, len(df) + 1)
    )

    return df


# ==========================================
# 02. Initialize simulation
# ==========================================

def build():

    rng = np.random.default_rng(
        RANDOM_SEED + 1
    )

    daily = read(
        "campaign_daily_performance"
    )

    campaigns = read(
        "campaigns"
    ).set_index("campaign_id")


        # ==========================================
    # 03. Campaign click allocation
    # ==========================================

    pool = np.repeat(

        np.arange(len(daily)),

        daily.clicks.to_numpy()

    )

    rows = rng.choice(

        pool,

        170_000,

        replace=False

    )

    cols = [
        "date",
        "channel_id",
        "campaign_id"
    ]

    clicks = daily.iloc[rows][cols].reset_index(
        drop=True
    )

    direct = pd.DataFrame({

        "date": rng.choice(
            daily.date.unique(),
            30_000
        ),

        "channel_id": 10,

        "campaign_id": None

    })

    s = pd.concat(

        [
            clicks.iloc[:120_000],
            direct
        ],

        ignore_index=True

    )

        # ==========================================
    # 04. Visitors and website sessions
    # ==========================================

    s["started_at"] = (

        s.pop("date")

        + pd.to_timedelta(

            rng.integers(
                0,
                85900,
                len(s)
            ),

            unit="s"

        )

    )

    s["visitor_id"] = rng.permutation(

        np.r_[

            1:80001,

            rng.integers(
                1,
                80001,
                70_000
            )

        ]

    )

    s["device"] = rng.choice(

        [
            "desktop",
            "mobile",
            "tablet"
        ],

        len(s),

        p=[0.58, 0.38, 0.04]

    )

    s["service_id"] = (

        s.campaign_id

        .map(campaigns.service_id)

        .fillna(

            pd.Series(

                rng.integers(
                    1,
                    9,
                    len(s)
                )

            )

        )

        .astype("int64")

    )

    s = number(

        s.sort_values("started_at"),

        "session_id"

    )

    v = s.groupby(

        "visitor_id",

        as_index=False

    ).started_at.min()

    v = v.rename(

        columns={

            "started_at": "first_session_at"

        }

    )

        # ==========================================
    # 05. Website interactions
    # ==========================================

    s["pricing"] = (
        rng.random(len(s)) < 0.52
    )

    eligible = (

        s.sample(

            frac=1,

            random_state=RANDOM_SEED

        )

        .drop_duplicates("visitor_id")

    )

    leads = eligible.sample(

        n=15_000,

        weights=(
            1 + eligible.pricing.astype(int)
        ),

        random_state=RANDOM_SEED

    ).copy()

    s["is_lead"] = s.session_id.isin(
        leads.session_id
    )

    events = []

    for name, delay, mask in [

        (
            "page_view",
            0,
            s.session_id > 0
        ),

        (
            "view_service",
            15,
            s.session_id > 0
        ),

        (
            "scroll",
            30,
            rng.random(len(s)) < 0.90
        ),

        (
            "view_pricing",
            60,
            s.pricing
        ),

        (
            "request_demo",
            90,
            s.is_lead | (
                rng.random(len(s)) < 0.06
            )
        ),

        (
            "generate_lead",
            120,
            s.is_lead
        )

    ]:

        e = s.loc[

            mask,

            [
                "session_id",
                "started_at"
            ]

        ].copy()

        e["event_name"] = name

        e["event_at"] = (

            e.pop("started_at")

            + pd.Timedelta(seconds=delay)

        )

        events.append(e)

    events = number(

        pd.concat(events).sort_values(
            "event_at"
        ),

        "event_id"

    )

        # ==========================================
    # 06. CRM lead generation
    # ==========================================

    leads = number(
        leads,
        "lead_id"
    )

    leads["created_at"] = (

        leads.started_at

        + pd.Timedelta(seconds=120)

    )

    leads["company_id"] = rng.choice(

        read("companies").company_id,

        len(leads)

    )

    leads["rep_id"] = rng.choice(

        read("sales_representatives").rep_id,

        len(leads)

    )

    score = (

        1

        + 2 * leads.pricing.astype(int)

        + leads.channel_id.isin(

            [2, 7, 9]

        ).astype(int)

        + (leads.device == "desktop").astype(int)

    )

    leads = leads[

        [
            "lead_id",
            "visitor_id",
            "session_id",
            "company_id",
            "rep_id",
            "service_id",
            "created_at"
        ]

    ]

        # ==========================================
    # 07. Sales opportunities
    # ==========================================

    opened = (

        leads.created_at

        + pd.to_timedelta(

            rng.integers(
                2,
                11,
                len(leads)
            ),

            unit="D"

        )

    )

    o = leads.loc[

        opened < END

    ].sample(

        n=6000,

        weights=score,

        random_state=RANDOM_SEED + 2

    ).copy()

    o["opened_at"] = opened.loc[o.index]

    o["closed_at"] = (

        o.opened_at

        + pd.to_timedelta(

            rng.integers(
                3,
                36,
                len(o)
            ),

            unit="D"

        )

    )

    o["closed_at"] = o.closed_at.where(

        o.closed_at < END

    )

    won = o.dropna(

        subset=["closed_at"]

    ).sample(

        n=2500,

        weights=score,

        random_state=RANDOM_SEED + 3

    )

    o["status"] = np.select(

        [
            o.index.isin(won.index),
            o.closed_at.isna()
        ],

        [
            "won",
            "open"
        ],

        default="lost"

    )

    o["deal_cents"] = rng.choice(

        [
            9900,
            24900,
            49900,
            99900
        ],

        len(o)

    )

    o = number(

        o[[

            "lead_id",
            "opened_at",
            "closed_at",
            "status",
            "deal_cents"

        ]],

        "opportunity_id"

    )

        # ==========================================
    # 08. Customer generation
    # ==========================================

    c = o.loc[

        o.status == "won"

    ].merge(

        leads,

        on="lead_id",

        validate="1:1"

    )

    c = number(

        c.rename(

            columns={

                "closed_at": "customer_since"

            }

        ),

        "customer_id"

    )


    # ==========================================
    # 09. Subscription generation
    # ==========================================

    sub = number(

        c[[

            "customer_id",
            "service_id",
            "customer_since",
            "deal_cents"

        ]].rename(

            columns={

                "customer_since": "start_at",

                "deal_cents": "monthly_cents"

            }

        ),

        "subscription_id"

    )

    c = c[[

        "customer_id",
        "opportunity_id",
        "company_id",
        "customer_since"

    ]]

    stop = (

        sub.start_at

        + pd.to_timedelta(

            rng.integers(
                90,
                1500,
                len(sub)
            ),

            unit="D"

        )

    )

    sub["cancelled_at"] = stop.where(
        stop < END
    )

        # ==========================================
    # 10. Monthly payment generation
    # ==========================================

    bills = []

    for m in range(36):

        due = (

            sub.start_at

            + pd.DateOffset(months=m)

        )

        b = sub.loc[

            due < sub.cancelled_at.fillna(END),

            [
                "subscription_id",
                "monthly_cents"
            ]

        ].copy()

        b["due_at"] = due.loc[b.index]

        b["failed"] = (

            (m > 0)

            & (

                rng.random(len(b)) < 0.04

            )

        )

        b["paid_cents"] = (

            b.monthly_cents.where(

                ~b.failed,

                0

            )

        )

        bills.append(b)

    p = number(

        pd.concat(bills).sort_values(
            "due_at"
        ),

        "payment_id"

    )

        # ==========================================
    # 11. Marketing touchpoints
    # ==========================================

    t = s[[

        "visitor_id",
        "session_id",
        "campaign_id",
        "channel_id",
        "started_at"

    ]].rename(

        columns={

            "started_at": "touch_at"

        }

    )

    t["kind"] = "visit"

    extra = clicks.iloc[120_000:].copy()

    extra["visitor_id"] = rng.choice(

        v.visitor_id,

        len(extra)

    )

    extra["touch_at"] = (

        extra.pop("date")

        + pd.to_timedelta(

            rng.integers(
                0,
                86400,
                len(extra)
            ),

            unit="s"

        )

    )

    extra["kind"] = "click_only"

    t = pd.concat(

        [
            t,
            extra
        ]

    ).sort_values("touch_at")

    t["session_id"] = (

        t.session_id.astype("Int64")

    )

    t = number(
        t,
        "touch_id"
    )

        # ==========================================
    # 12. Return enterprise datasets
    # ==========================================

    return {

        "visitors": v,

        "website_sessions": s.drop(

            columns=[
                "pricing",
                "is_lead"
            ]

        ),

        "website_events": events,

        "leads": leads,

        "opportunities": o,

        "customers": c,

        "subscriptions": sub,

        "payments": p,

        "marketing_touchpoints": t

    }

# ==========================================
# 13. Execute simulation
# ==========================================

def main():

    tables = build()

    total_records = 0

    print("=" * 70)

    print("IM CLOUD TECHNOLOGIES")

    print("CUSTOMER JOURNEY AND CRM SIMULATION")

    print("=" * 70)

    for name, df in tables.items():

        output = SYNTHETIC_DIR / f"{name}.parquet"

        df.to_parquet(

            output,

            index=False,

            compression="snappy"

        )

        total_records += len(df)

        print(
            f"{name:<35} {len(df):>12,}"
        )

    payments = tables["payments"]

    opportunities = tables["opportunities"]

    subscriptions = tables["subscriptions"]

    collected = (
        payments["paid_cents"].sum() / 100
    )

    invoiced = (
        payments["monthly_cents"].sum() / 100
    )

    print("=" * 70)

    print(f"Tables generated: {len(tables)}")

    print(f"Total records: {total_records:,}")

    print(f"Total invoiced: ${invoiced:,.2f}")

    print(f"Total collected: ${collected:,.2f}")

    print(
        f"Failed payment value: "
        f"${invoiced - collected:,.2f}"
    )

    print(
        "Cancelled subscriptions:",
        subscriptions["cancelled_at"].notna().sum()
    )

    print("\nOPPORTUNITY STATUS")

    print(
        opportunities["status"].value_counts()
    )

    print("\nEVENT DISTRIBUTION")

    print(
        tables["website_events"][
            "event_name"
        ].value_counts()
    )

    print("\nCUSTOMER JOURNEY GENERATION COMPLETED")


if __name__ == "__main__":

    main()