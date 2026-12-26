"""
Enterprise marketing master data and campaign generator.

Organization: IM Cloud Technologies
Simulation period: 2023-01-01 to 2025-12-31
"""

import numpy as np
import pandas as pd

from config.paths import SYNTHETIC_DIR

from config.settings import (

    DATA_START_DATE,
    DATA_END_DATE,
    RANDOM_SEED

)


# ==========================================
# 01. Initialize simulation
# ==========================================

def build_core(seed=RANDOM_SEED):

    """Generate marketing master and campaign data."""

    rng = np.random.default_rng(seed)

    days = pd.date_range(
        DATA_START_DATE,
        DATA_END_DATE
    )

    months = pd.date_range(
        days[0],
        days[-1],
        freq="MS"
    )


        # ==========================================
    # 02. Marketing channels
    # ==========================================

    channels = pd.DataFrame({

        "channel_id": range(1, 11),

        "channel": [

            "Google Ads",
            "LinkedIn Ads",
            "Facebook Ads",
            "Instagram Ads",
            "YouTube",
            "Organic Search",
            "Email",
            "Referral",
            "Webinars",
            "Direct"

        ],

        "monthly_budget_usd": [

            5000,
            4500,
            1800,
            1200,
            1500,
            2200,
            800,
            900,
            1100,
            0

        ]

    })


        # ==========================================
    # 03. Technology services
    # ==========================================

    services = pd.DataFrame({

        "service_id": range(1, 9),

        "service": [

            "AI Consulting",
            "Cloud Migration",
            "Data Engineering",
            "Business Intelligence",
            "ML Consulting",
            "Automation",
            "Software Development",
            "SaaS Subscription"

        ]

    })


        # ==========================================
    # 04. Sales representatives
    # ==========================================

    reps = pd.DataFrame({

        "rep_id": range(1, 26),

        "territory": np.resize(

            [
                "Americas",
                "EMEA",
                "APAC"
            ],

            25

        )

    })


    # ==========================================
    # 05. Potential customer companies
    # ==========================================

    companies = pd.DataFrame({

        "company_id": range(1, 5001),

        "company_name": [

            f"Demo Company {i:04d}"

            for i in range(1, 5001)

        ],

        "industry": rng.choice(

            [
                "Retail",
                "Finance",
                "Healthcare",
                "IT",
                "Manufacturing",
                "Logistics"
            ],

            5000

        ),

        "employees": rng.integers(

            10,
            5001,
            5000

        )

    })


        # ==========================================
    # 06. Marketing campaign generation
    # ==========================================

    starts = rng.integers(

        0,

        len(days) - 269,

        141

    )

    ends = (

        starts

        + rng.integers(
            180,
            271,
            141
        )

        - 1

    )

    campaigns = pd.DataFrame({

        "campaign_id": [

            f"CMP{i:03d}"

            for i in range(1, 151)

        ],

        "channel_id": np.r_[

            1:10,

            rng.integers(
                1, 10, 141
            )

        ],

        "service_id": rng.integers(

            1,
            9,
            150

        ),

        "start_date": days[

            np.r_[

                np.zeros(
                    9,
                    dtype=int
                ),

                starts

            ]

        ],

        "end_date": days[

            np.r_[

                np.full(
                    9,
                    len(days) - 1
                ),

                ends

            ]

        ]

    })


        # ==========================================
    # 07. Monthly marketing budgets
    # ==========================================

    budgets = pd.MultiIndex.from_product(

        [
            months,
            channels.channel_id
        ],

        names=[
            "month",
            "channel_id"
        ]

    ).to_frame(index=False)

    base = budgets.channel_id.map(

        channels.set_index(
            "channel_id"
        ).monthly_budget_usd

    )

    growth = (

        1

        + 0.10 * (

            budgets.month.dt.year
            - days[0].year

        )

    )

    seasonal = np.where(

        budgets.month.dt.month.isin(
            [10, 11]
        ),

        1.2,

        1

    )

    budgets["budget_cents"] = (

        base
        * growth
        * seasonal
        * 100

    ).round().astype("int64")


        # ==========================================
    # 08. Daily campaign activity
    # ==========================================

    daily = campaigns.merge(

        pd.DataFrame({
            "date": days
        }),

        how="cross"

    )

    daily = daily.loc[

        daily.date.between(

            daily.start_date,
            daily.end_date

        ),

        [
            "campaign_id",
            "channel_id",
            "date"
        ]

    ].copy()

    daily["month"] = (

        daily.date

        .dt.to_period("M")

        .dt.to_timestamp()

    )

    keys = [
        "month",
        "channel_id"
    ]

    budgets["utilization"] = rng.uniform(

        0.80,
        1.08,
        len(budgets)

    )

    daily = daily.merge(

        budgets,

        on=keys,

        validate="many_to_one"

    )

    daily["weight"] = rng.uniform(

        0.5,
        1.5,
        len(daily)

    )

    daily.loc[

        daily.date.dt.day_of_week >= 5,

        "weight"

    ] *= 0.65

    share = (

        daily.weight

        / daily.groupby(
            keys
        ).weight.transform("sum")

    )

    daily["spend_cents"] = (

        daily.budget_cents

        * daily.utilization

        * share

    ).round().astype("int64")


        # ==========================================
    # 09. Marketing delivery simulation
    # ==========================================

    cpm = np.array([

        0,
        40,
        65,
        20,
        18,
        14,
        25,
        12,
        35,
        70

    ])

    ctr = np.array([

        0,
        0.018,
        0.012,
        0.008,
        0.007,
        0.004,
        0.016,
        0.025,
        0.015,
        0.020

    ])

    ids = daily.channel_id.to_numpy()

    daily["impressions"] = rng.poisson(

        daily.spend_cents.to_numpy()

        * 10

        / cpm[ids]

    )

    daily["clicks"] = rng.binomial(

        daily.impressions.to_numpy(),

        ctr[ids]

    )

    daily = daily.drop(

        columns=[

            "budget_cents",
            "weight",
            "utilization"

        ]

    )


    # ==========================================
    # 10. Return generated tables
    # ==========================================

    return {

        "marketing_channels": channels,

        "services": services,

        "sales_representatives": reps,

        "companies": companies,

        "campaigns": campaigns,

        "marketing_budgets": budgets.drop(
            columns="utilization"
        ),

        "campaign_daily_performance": daily

    }


# ==========================================
# 11. Execute and save datasets
# ==========================================

def main():

    tables = build_core()

    SYNTHETIC_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("=" * 70)

    print("IM CLOUD TECHNOLOGIES")

    print("MARKETING CORE DATA GENERATION")

    print("=" * 70)

    total_records = 0

    for name, frame in tables.items():

        output_file = (
            SYNTHETIC_DIR / f"{name}.parquet"
        )

        frame.to_parquet(

            output_file,

            index=False,

            compression="snappy"

        )

        total_records += len(frame)

        print(
            f"{name:<35} {len(frame):>12,}"
        )

    daily = tables[
        "campaign_daily_performance"
    ]

    total_spend = (
        daily["spend_cents"].sum() / 100
    )

    total_impressions = (
        daily["impressions"].sum()
    )

    total_clicks = (
        daily["clicks"].sum()
    )

    overall_ctr = (

        total_clicks

        / total_impressions

        * 100

    )

    print("=" * 70)

    print(f"Tables generated: {len(tables)}")

    print(f"Total records: {total_records:,}")

    print(f"Marketing spend: ${total_spend:,.2f}")

    print(f"Impressions: {total_impressions:,}")

    print(f"Clicks: {total_clicks:,}")

    print(f"Overall CTR: {overall_ctr:.2f}%")

    print(f"Output directory: {SYNTHETIC_DIR}")

    print("MARKETING CORE GENERATION COMPLETED")


if __name__ == "__main__":

    main()


