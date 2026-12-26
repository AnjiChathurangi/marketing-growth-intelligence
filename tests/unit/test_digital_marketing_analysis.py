import math

import pandas as pd
import pytest

from src.analytics.digital_marketing_analysis import (

    analyze_competitors,

    analyze_content_formats,

    analyze_email,

    analyze_seo,

    analyze_social,

    calculate_rate
)


@pytest.fixture
def email():

    return pd.DataFrame({

        "email_id": [1, 2],

        "sent": [100, 100],

        "delivered": [100, 80],

        "opened": [50, 40],

        "clicked": [10, 8],

        "ctr_pct": [10.0, 10.0]
    })


@pytest.fixture
def seo():

    return pd.DataFrame({

        "keyword": ["AI", "Cloud", "Data"],

        "impressions": [1000, 500, 100],

        "clicks": [10, 20, 10],

        "ctr_pct": [1.0, 4.0, 10.0],

        "weighted_position": [15, 5, 25]
    })


@pytest.fixture
def social():

    return pd.DataFrame({

        "platform": [

            "LinkedIn",

            "LinkedIn",

            "YouTube"
        ],

        "content_format": [

            "Video",

            "Image",

            "Video"
        ],

        "posts": [10, 5, 10],

        "impressions": [1000, 500, 2000],

        "engagements": [100, 25, 80],

        "engagement_rate_pct": [10, 5, 4]
    })


@pytest.fixture
def competitors():

    dates = pd.date_range(

        "2024-01-01",

        periods=13,

        freq="MS"
    )

    return pd.DataFrame({

        "competitor_id": [1] * 13,

        "competitor": ["Rival A"] * 13,

        "month": dates,

        "observed_days": dates.days_in_month,

        "avg_daily_visits": [

            100, 110, 120, 130,

            140, 150, 160, 170,

            180, 190, 200, 210, 220
        ],

        "traffic_rank": [1] * 13
    })


def test_rate():

    assert calculate_rate(25, 100) == 25


def test_zero_denominator():

    assert math.isnan(

        calculate_rate(10, 0)
    )


def test_email_sent(email):

    summary, _ = analyze_email(email)

    assert summary.iloc[0]["sent"] == 200


def test_email_delivery(email):

    summary, _ = analyze_email(email)

    assert summary.iloc[0][

        "delivery_rate_pct"

    ] == pytest.approx(90)


def test_email_open_rate(email):

    summary, _ = analyze_email(email)

    assert summary.iloc[0][

        "open_rate_pct"

    ] == pytest.approx(50)


def test_email_ctr(email):

    summary, _ = analyze_email(email)

    assert summary.iloc[0][

        "ctr_pct"

    ] == pytest.approx(10)


def test_email_ctor(email):

    summary, _ = analyze_email(email)

    assert summary.iloc[0][

        "ctor_pct"

    ] == pytest.approx(20)


def test_undelivered(email):

    summary, _ = analyze_email(email)

    assert summary.iloc[0]["undelivered"] == 20


def test_email_campaign_count(email):

    _, campaigns = analyze_email(email)

    assert len(campaigns) == 2


def test_seo_additional_clicks(seo):

    result = analyze_seo(seo)

    ai = result.loc[

        result["keyword"] == "AI"

    ].iloc[0]

    assert ai[

        "potential_additional_clicks"

    ] == pytest.approx(15)


def test_seo_non_negative_opportunity(seo):

    result = analyze_seo(seo)

    assert (

        result["potential_additional_clicks"] >= 0

    ).all()


def test_seo_ctr_review(seo):

    result = analyze_seo(seo)

    ai = result.loc[

        result["keyword"] == "AI"

    ].iloc[0]

    assert ai["seo_category"] == "Investigate CTR"


def test_seo_visibility(seo):

    result = analyze_seo(seo)

    cloud = result.loc[

        result["keyword"] == "Cloud"

    ].iloc[0]

    assert cloud["seo_category"] == (

        "Maintain visibility"
    )


def test_social_platform_count(social):

    result = analyze_social(social)

    assert len(result) == 2


def test_social_post_reconciliation(social):

    result = analyze_social(social)

    assert result["posts"].sum() == 25


def test_social_engagement_reconciliation(social):

    result = analyze_social(social)

    assert result["engagements"].sum() == 205


def test_weighted_social_engagement(social):

    result = analyze_social(social)

    linkedin = result.loc[

        result["platform"] == "LinkedIn"

    ].iloc[0]

    assert linkedin[

        "engagement_rate_pct"

    ] == pytest.approx(

        125 / 1500 * 100
    )


def test_social_ranking(social):

    result = analyze_social(social)

    assert result.iloc[0]["platform"] == "LinkedIn"


def test_content_format_rank(social):

    result = analyze_content_formats(social)

    video = result.loc[

        (result["platform"] == "LinkedIn")

        & (result["content_format"] == "Video")

    ].iloc[0]

    assert video["platform_format_rank"] == 1


def test_content_benchmark(social):

    result = analyze_content_formats(social)

    linkedin = result.loc[

        result["platform"] == "LinkedIn"

    ]

    assert linkedin[

        "platform_benchmark_pct"

    ].iloc[0] == pytest.approx(

        125 / 1500 * 100
    )


def test_competitor_latest_month(competitors):

    _, latest = analyze_competitors(competitors)

    assert len(latest) == 1

    assert latest.iloc[0]["month"] == (

        pd.Timestamp("2025-01-01")
    )


def test_competitor_three_month_growth(competitors):

    _, latest = analyze_competitors(competitors)

    assert latest.iloc[0][

        "growth_3m_pct"

    ] == pytest.approx(

        (220 / 190 - 1) * 100
    )


def test_competitor_annual_growth(competitors):

    _, latest = analyze_competitors(competitors)

    assert latest.iloc[0][

        "growth_12m_pct"

    ] == pytest.approx(120)


def test_competitor_growth_signal(competitors):

    _, latest = analyze_competitors(competitors)

    assert latest.iloc[0]["market_signal"] == (

        "Investigate competitor growth"
    )


def test_competitor_data_coverage(competitors):

    competitors.loc[12, "observed_days"] = 10

    _, latest = analyze_competitors(competitors)

    assert latest.iloc[0]["market_signal"] == (

        "Review data coverage"
    )