"""
Marketing intelligence and experimentation generator.

Organization: IM Cloud Technologies
"""

import numpy as np
import pandas as pd

from config.settings import (
    RANDOM_SEED,
    DATA_START_DATE,
    DATA_END_DATE
)

from config.paths import SYNTHETIC_DIR

from src.data_generation.journey import (
    read,
    number
)


DAYS = pd.date_range(
    DATA_START_DATE,
    DATA_END_DATE
)

# ==========================================
# 01. Email marketing
# ==========================================

def email(rng):

    """Generate email campaigns and interactions."""

    leads = read("leads")

    d = read("campaign_daily_performance")

    sends = d.loc[

        (d.channel_id == 7)

        & (d.date >= DAYS[180]),

        [
            "campaign_id",
            "date"
        ]

    ].sample(

        100,

        random_state=RANDOM_SEED

    )

    sends = number(

        sends.sort_values("date"),

        "email_id"

    )

    sends["sent_at"] = (

        sends.pop("date")

        + pd.Timedelta(hours=10)

    )

    batches = []

    for row in sends.itertuples():

        pool = leads.loc[

            leads.created_at < row.sent_at,

            "lead_id"

        ]

        delivered = (

            rng.random(1000) < 0.97

        )

        opened = (

            delivered

            & (

                rng.random(1000)

                < rng.uniform(0.2, 0.5)

            )

        )

        clicked = (

            opened

            & (rng.random(1000) < 0.16)

        )

        batches.append(

            pd.DataFrame({

                "email_id": row.email_id,

                "lead_id": rng.choice(

                    pool,

                    1000,

                    replace=False

                ),

                "delivered": delivered,

                "opened": opened,

                "clicked": clicked

            })

        )

    return (

        sends,

        pd.concat(
            batches,
            ignore_index=True
        )

    )


# ==========================================
# 02. Search engine optimization
# ==========================================

def seo(rng):

    """Generate SEO keywords and daily performance."""

    services = read(

        "services"

    ).set_index("service_id").service

    keys = pd.DataFrame({

        "keyword_id": range(1, 501),

        "service_id": np.resize(

            services.index.to_numpy(),

            500

        )

    })

    topics = [

        "pricing",
        "consultants",
        "solutions",
        "providers",
        "services",
        "tools",
        "partners",
        "cost"

    ]

    markets = [

        "US",
        "UK",
        "Canada",
        "India",
        "Australia",
        "Singapore",
        "UAE",
        "Germany"

    ]

    keys["keyword"] = [

        (
            f"{services.loc[s]} "
            f"{topics[i // 8 % 8]} "
            f"{markets[i // 64]}"
        )

        for i, s in enumerate(
            keys.service_id
        )

    ]

    d = read(
        "campaign_daily_performance"
    )

    totals = (

        d[d.channel_id == 6]

        .groupby("date")[

            [
                "impressions",
                "clicks"
            ]

        ].sum()

    )

    parts = []

    for row in totals.itertuples():

        ids = rng.choice(

            keys.keyword_id,

            100,

            replace=False

        )

        rank = rng.permutation(

            np.arange(1, 101)

        )

        weights = 1 / np.sqrt(rank)

        clicks = rng.multinomial(

            row.clicks,

            weights / weights.sum()

        )

        rest = rng.multinomial(

            row.impressions - row.clicks,

            np.full(100, 0.01)

        )

        parts.append(

            pd.DataFrame({

                "date": row.Index,

                "keyword_id": ids,

                "position": rank,

                "clicks": clicks,

                "impressions": clicks + rest

            })

        )

    return (

        keys,

        pd.concat(
            parts,
            ignore_index=True
        )

    )


# ==========================================
# 03. Social media and competitors
# ==========================================

def market(rng):

    """Generate social media and market data."""

    posts = pd.DataFrame({

        "date": rng.choice(
            DAYS,
            5000
        ),

        "platform": rng.choice(

            [
                "LinkedIn",
                "Instagram",
                "Facebook",
                "YouTube"
            ],

            5000

        ),

        "format": rng.choice(

            [
                "video",
                "image",
                "article"
            ],

            5000

        ),

        "impressions": rng.integers(

            100,
            10001,
            5000

        )

    })

    posts["engagements"] = rng.binomial(

        posts.impressions.to_numpy(),

        np.where(

            posts.format == "video",

            0.055,

            0.035

        )

    )

    rivals = pd.DataFrame({

        "competitor_id": range(1, 11),

        "name": [

            f"Demo Rival {i}"

            for i in range(1, 11)

        ]

    })

    metrics = rivals[

        ["competitor_id"]

    ].merge(

        pd.DataFrame({
            "date": DAYS
        }),

        how="cross"

    )

    base = rng.integers(

        300,

        3000,

        10

    )[

        metrics.competitor_id.to_numpy() - 1

    ]

    trend = (

        1

        + 0.25

        * (metrics.date - DAYS[0]).dt.days

        / len(DAYS)

    )

    metrics["estimated_visits"] = rng.poisson(

        base * trend

    )

    return (

        number(posts, "post_id"),

        rivals,

        metrics

    )


# ==========================================
# 04. Marketing A/B experiments
# ==========================================

def experiments(rng):

    """Generate randomized marketing experiments."""

    names = [

        "CTA wording",
        "Hero copy",
        "Form length",
        "Pricing layout",
        "Demo banner",
        "Video",
        "FAQ",
        "Page title",
        "Testimonials",
        "Chat"

    ]

    tests = pd.DataFrame({

        "experiment_id": range(1, 11),

        "name": names

    })

    visitors = rng.choice(

        read("visitors").visitor_id,

        50000,

        replace=False

    )

    lifts = [

        0,
        0.02,
        0.04,
        -0.02,
        0,
        0.01,
        0.03,
        0,
        -0.01,
        0.025

    ]

    blocks = []

    for i, lift in enumerate(lifts):

        arm = rng.permutation(

            np.repeat(

                ["A", "B"],

                2500

            )

        )

        probability = (

            0.10

            + (arm == "B") * lift

        )

        blocks.append(

            pd.DataFrame({

                "experiment_id": i + 1,

                "visitor_id": visitors[

                    i * 5000:(i + 1) * 5000

                ],

                "variant": arm,

                "demo_clicked": (

                    rng.random(5000)
                    < probability

                )

            })

        )

    return (

        tests,

        pd.concat(

            blocks,

            ignore_index=True

        )

    )


# ==========================================
# 05. Combine marketing intelligence tables
# ==========================================

def build():

    rng = np.random.default_rng(
        RANDOM_SEED + 2
    )

    sends, responses = email(rng)

    keys, search = seo(rng)

    posts, rivals, metrics = market(rng)

    tests, assignments = experiments(rng)

    return {

        "email_campaigns": sends,

        "email_interactions": responses,

        "seo_keywords": keys,

        "seo_daily_performance": search,

        "social_media_posts": posts,

        "competitors": rivals,

        "competitor_metrics": metrics,

        "experiments": tests,

        "experiment_assignments": assignments

    }


# ==========================================
# 06. Execute and save datasets
# ==========================================

def main():

    tables = build()

    total_records = 0

    print("=" * 70)

    print("IM CLOUD TECHNOLOGIES")

    print("MARKETING INTELLIGENCE SIMULATION")

    print("=" * 70)

    for name, df in tables.items():

        output = (
            SYNTHETIC_DIR / f"{name}.parquet"
        )

        df.to_parquet(

            output,

            index=False,

            compression="snappy"

        )

        total_records += len(df)

        print(
            f"{name:<35} {len(df):>12,}"
        )

    responses = tables["email_interactions"]

    seo_data = tables["seo_daily_performance"]

    assignments = tables[
        "experiment_assignments"
    ]

    delivered = responses["delivered"].sum()

    opened = responses["opened"].sum()

    clicked = responses["clicked"].sum()

    print("=" * 70)

    print(f"Tables generated: {len(tables)}")

    print(f"Total records: {total_records:,}")

    print("\nEMAIL PERFORMANCE")

    print(f"Emails sent: {len(responses):,}")

    print(f"Delivered: {delivered:,}")

    print(f"Opened: {opened:,}")

    print(f"Clicked: {clicked:,}")

    print(
        f"Open rate: "
        f"{opened / delivered * 100:.2f}%"
    )

    print(
        f"Click-through rate: "
        f"{clicked / delivered * 100:.2f}%"
    )

    print("\nSEO PERFORMANCE")

    print(
        f"Impressions: "
        f"{seo_data['impressions'].sum():,}"
    )

    print(
        f"Clicks: "
        f"{seo_data['clicks'].sum():,}"
    )

    print("\nEXPERIMENT ASSIGNMENTS")

    print(

        assignments.groupby(

            ["experiment_id", "variant"]

        ).size().unstack()

    )

    print("\nMARKETING INTELLIGENCE GENERATION COMPLETED")


if __name__ == "__main__":

    main()