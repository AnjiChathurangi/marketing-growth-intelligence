"""Enterprise data quality integration tests."""

import pandas as pd
import pytest

from config.paths import SYNTHETIC_DIR

from src.validation.quality import (

    RAW,
    CLEAN,
    HOLD,
    AUDIT,
    KEYS,
    load

)


@pytest.fixture(scope="module")
def report():

    return pd.read_csv(

        AUDIT / "quality_report.csv"

    ).set_index("table")


@pytest.fixture(scope="module")
def source_checks():

    return pd.read_csv(

        AUDIT / "source_checks.csv"

    )


@pytest.fixture(scope="module")
def clean_checks():

    return pd.read_csv(

        AUDIT / "clean_checks.csv"

    )


def test_table_count(report):

    assert len(report) == 25


@pytest.mark.parametrize(

    "folder",

    [
        SYNTHETIC_DIR,
        RAW,
        CLEAN
    ]

)
def test_dataset_files(folder):

    for name in KEYS:

        assert (

            folder / f"{name}.parquet"

        ).is_file()


def test_original_integrity(source_checks):

    assert len(source_checks) == 59

    assert source_checks.violations.sum() == 0


def test_clean_integrity(clean_checks):

    assert len(clean_checks) == 59

    assert clean_checks.violations.sum() == 0


def test_raw_record_count(report):

    assert report.raw.sum() == 1_366_432


def test_duplicate_count(report):

    assert report.duplicates.sum() == 25


def test_corrected_count(report):

    assert report.corrected.sum() == 60


def test_quarantine_count(report):

    assert report.quarantined.sum() == 30


def test_cleaned_record_count(report):

    assert report.cleaned.sum() == 1_366_377


def test_record_reconciliation(report):

    assert (

        report.raw

        == report.cleaned

        + report.duplicates

        + report.quarantined

    ).all()


def test_payment_duplicates_removed():

    payments = load(
        CLEAN,
        "payments"
    )

    assert payments.payment_id.is_unique


def test_payment_restoration():

    original = load(

        SYNTHETIC_DIR,

        "payments"

    )

    cleaned = load(

        CLEAN,

        "payments"

    )

    pd.testing.assert_frame_equal(

        original,

        cleaned

    )


def test_collected_revenue():

    payments = load(
        CLEAN,
        "payments"
    )

    assert (

        payments.paid_cents.sum()

        == 1_568_550_100

    )


def test_invoiced_revenue():

    payments = load(
        CLEAN,
        "payments"
    )

    assert (

        payments.monthly_cents.sum()

        == 1_631_400_100

    )


def test_failed_payment_value():

    payments = load(
        CLEAN,
        "payments"
    )

    failed = payments.loc[

        payments.failed,

        "monthly_cents"

    ].sum()

    assert failed == 62_850_000


@pytest.mark.parametrize(

    "name",

    [
        "companies",
        "opportunities"
    ]

)
def test_text_restoration(name):

    original = load(
        SYNTHETIC_DIR,
        name
    )

    cleaned = load(
        CLEAN,
        name
    )

    pd.testing.assert_frame_equal(

        original,

        cleaned

    )


def test_company_whitespace():

    companies = load(
        CLEAN,
        "companies"
    )

    assert (

        companies.company_name

        == companies.company_name.str.strip()

    ).all()


def test_opportunity_categories():

    opportunities = load(
        CLEAN,
        "opportunities"
    )

    assert set(

        opportunities.status

    ) == {

        "won",
        "lost",
        "open"

    }


def test_social_media_quarantine():

    held = load(

        HOLD,

        "social_media_posts"

    )

    assert len(held) == 20

    assert held.reason.value_counts().to_dict() == {

        "negative_impressions": 12,

        "missing_platform": 8

    }


def test_competitor_quarantine():

    held = load(

        HOLD,

        "competitor_metrics"

    )

    assert len(held) == 10

    assert (

        held.reason == "orphan_competitor"

    ).all()


def test_clean_social_media():

    posts = load(

        CLEAN,

        "social_media_posts"

    )

    assert len(posts) == 4980

    assert posts.platform.notna().all()

    assert (
        posts.impressions >= 0
    ).all()


def test_clean_competitor_metrics():

    metrics = load(

        CLEAN,

        "competitor_metrics"

    )

    rivals = load(

        CLEAN,

        "competitors"

    )

    assert len(metrics) == 10950

    assert metrics.competitor_id.isin(

        rivals.competitor_id

    ).all()


def test_source_unchanged():

    payments = load(

        SYNTHETIC_DIR,

        "payments"

    )

    posts = load(

        SYNTHETIC_DIR,

        "social_media_posts"

    )

    assert len(payments) == 35849

    assert len(posts) == 5000