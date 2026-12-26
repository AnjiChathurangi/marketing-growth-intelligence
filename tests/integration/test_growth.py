"""Marketing intelligence integration tests."""

import pandas as pd
import pytest

from src.data_generation.growth import (
    read,
    DAYS
)


@pytest.fixture(scope="module")
def tables():

    names = [

        "email_campaigns",
        "email_interactions",
        "seo_keywords",
        "seo_daily_performance",
        "social_media_posts",
        "competitors",
        "competitor_metrics",
        "experiments",
        "experiment_assignments"

    ]

    return {

        name: read(name)

        for name in names

    }


@pytest.mark.parametrize(

    "name,expected",

    [

        ("email_campaigns", 100),

        ("email_interactions", 100000),

        ("seo_keywords", 500),

        ("seo_daily_performance", 109600),

        ("social_media_posts", 5000),

        ("competitors", 10),

        ("competitor_metrics", 10960),

        ("experiments", 10),

        ("experiment_assignments", 50000)

    ]

)
def test_record_counts(
    tables,
    name,
    expected
):

    assert len(tables[name]) == expected


@pytest.mark.parametrize(

    "name,key",

    [

        ("email_campaigns", "email_id"),

        ("seo_keywords", "keyword_id"),

        ("social_media_posts", "post_id"),

        ("competitors", "competitor_id"),

        ("experiments", "experiment_id")

    ]

)
def test_primary_keys(
    tables,
    name,
    key
):

    assert tables[name][key].is_unique

    assert tables[name][key].notna().all()


def test_email_campaign_fk(tables):

    campaigns = read("campaigns")

    valid = campaigns.loc[

        campaigns.channel_id == 7,

        "campaign_id"

    ]

    assert tables["email_campaigns"][
        "campaign_id"
    ].isin(valid).all()


def test_email_unique_recipients(tables):

    responses = tables["email_interactions"]

    assert not responses.duplicated(

        ["email_id", "lead_id"]

    ).any()


def test_email_recipient_counts(tables):

    counts = tables[

        "email_interactions"

    ].groupby("email_id").size()

    assert (counts == 1000).all()


def test_email_delivery_logic(tables):

    r = tables["email_interactions"]

    assert (
        r.opened <= r.delivered
    ).all()

    assert (
        r.clicked <= r.opened
    ).all()


def test_email_temporal_integrity(tables):

    sends = tables["email_campaigns"]

    responses = tables["email_interactions"]

    leads = read("leads")

    created = responses.lead_id.map(

        leads.set_index(
            "lead_id"
        ).created_at

    )

    sent = responses.email_id.map(

        sends.set_index(
            "email_id"
        ).sent_at

    )

    assert (created < sent).all()


def test_keyword_uniqueness(tables):

    assert tables["seo_keywords"][
        "keyword"
    ].nunique() == 500


def test_keyword_service_fk(tables):

    assert tables["seo_keywords"][
        "service_id"
    ].isin(

        read("services").service_id

    ).all()


def test_seo_keyword_fk(tables):

    assert tables["seo_daily_performance"][
        "keyword_id"
    ].isin(

        tables["seo_keywords"].keyword_id

    ).all()


def test_seo_unique_grain(tables):

    seo = tables["seo_daily_performance"]

    assert not seo.duplicated(

        ["date", "keyword_id"]

    ).any()


def test_seo_positions(tables):

    seo = tables["seo_daily_performance"]

    assert seo.position.between(
        1, 100
    ).all()


def test_seo_click_logic(tables):

    seo = tables["seo_daily_performance"]

    assert (
        seo.clicks <= seo.impressions
    ).all()

    assert (
        seo.clicks >= 0
    ).all()


def test_seo_daily_reconciliation(tables):

    seo = tables["seo_daily_performance"]

    daily = read(
        "campaign_daily_performance"
    )

    cols = [
        "clicks",
        "impressions"
    ]

    actual = seo.groupby(
        "date"
    )[cols].sum()

    expected = daily[

        daily.channel_id == 6

    ].groupby("date")[cols].sum()

    pd.testing.assert_frame_equal(

        actual,

        expected,

        check_dtype=False

    )


def test_social_media_engagement(tables):

    posts = tables["social_media_posts"]

    assert (

        posts.engagements
        <= posts.impressions

    ).all()


def test_social_platforms(tables):

    platforms = {

        "LinkedIn",
        "Instagram",
        "Facebook",
        "YouTube"

    }

    assert set(

        tables["social_media_posts"].platform

    ) == platforms


def test_competitor_fk(tables):

    assert tables["competitor_metrics"][
        "competitor_id"
    ].isin(

        tables["competitors"].competitor_id

    ).all()


def test_competitor_daily_grain(tables):

    metrics = tables["competitor_metrics"]

    assert not metrics.duplicated(

        ["competitor_id", "date"]

    ).any()


def test_competitor_coverage(tables):

    metrics = tables["competitor_metrics"]

    assert len(metrics) == 10 * len(DAYS)

    assert metrics.date.isin(DAYS).all()


def test_competitor_traffic(tables):

    assert (

        tables["competitor_metrics"]
        .estimated_visits >= 0

    ).all()


def test_experiment_fk(tables):

    assignments = tables[
        "experiment_assignments"
    ]

    assert assignments.experiment_id.isin(

        tables["experiments"].experiment_id

    ).all()


def test_experiment_visitor_fk(tables):

    assignments = tables[
        "experiment_assignments"
    ]

    assert assignments.visitor_id.isin(

        read("visitors").visitor_id

    ).all()


def test_experiment_no_contamination(tables):

    assignments = tables[
        "experiment_assignments"
    ]

    assert assignments.visitor_id.is_unique


def test_experiment_variants(tables):

    assignments = tables[
        "experiment_assignments"
    ]

    assert set(

        assignments.variant

    ) == {"A", "B"}


def test_experiment_balance(tables):

    assignments = tables[
        "experiment_assignments"
    ]

    counts = assignments.groupby(

        ["experiment_id", "variant"]

    ).size().unstack()

    assert counts.shape == (10, 2)

    assert (counts == 2500).all().all()


def test_experiment_binary_outcomes(tables):

    assignments = tables[
        "experiment_assignments"
    ]

    assert assignments.demo_clicked.isin(

        [True, False]

    ).all()


def test_no_missing_values(tables):

    for frame in tables.values():

        assert not frame.isna().any().any()