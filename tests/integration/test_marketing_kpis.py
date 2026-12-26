from decimal import Decimal

import pytest

from src.database.load_postgres import connect


@pytest.fixture(scope="module")
def db():

    with connect() as connection:

        yield connection


def fetch_one(db, query):

    with db.cursor() as cursor:

        cursor.execute(query)

        return cursor.fetchone()


def test_analytics_views_exist(db):

    result = fetch_one(
        db,
        """
        SELECT COUNT(*)
        FROM information_schema.views
        WHERE table_schema = 'analytics'
        AND table_name IN (
            'v_channel_month',
            'v_lead_outcomes',
            'v_channel_kpis',
            'v_subscription_month',
            'v_monthly_performance'
        )
        """
    )

    assert result[0] == 5


def test_channel_month_count(db):

    result = fetch_one(
        db,
        """
        SELECT COUNT(*)
        FROM analytics.v_channel_month
        """
    )

    assert result[0] == 360


def test_marketing_budget(db):

    result = fetch_one(
        db,
        """
        SELECT
            SUM(budget_usd),
            SUM(spend_usd),
            SUM(remaining_usd)
        FROM analytics.v_channel_month
        """
    )

    assert result[0] == Decimal("777480.00")

    assert result[1] == Decimal("727039.95")

    assert result[2] == Decimal("50440.05")


def test_campaign_metrics(db):

    result = fetch_one(
        db,
        """
        SELECT
            SUM(impressions),
            SUM(clicks)
        FROM analytics.v_channel_month
        """
    )

    assert result[0] == 24_943_861

    assert result[1] == 323_982


def test_overspending_detection(db):

    result = fetch_one(
        db,
        """
        SELECT COUNT(*)
        FROM analytics.v_channel_month
        WHERE remaining_usd < 0
        """
    )

    assert result[0] == 81


def test_unique_lead_outcomes(db):

    result = fetch_one(
        db,
        """
        SELECT
            COUNT(*),
            COUNT(DISTINCT lead_id)
        FROM analytics.v_lead_outcomes
        """
    )

    assert result[0] == 15_000

    assert result[1] == 15_000

    assert result[0] == result[1]


def test_pipeline_counts(db):

    result = fetch_one(
        db,
        """
        SELECT
            COUNT(opportunity_id),
            COUNT(customer_id)
        FROM analytics.v_lead_outcomes
        """
    )

    assert result[0] == 6_000

    assert result[1] == 2_500


def test_channel_reconciliation(db):

    result = fetch_one(
        db,
        """
        SELECT
            COUNT(*),
            SUM(leads),
            SUM(customers),
            SUM(collected_usd)
        FROM analytics.v_channel_kpis
        """
    )

    assert result[0] == 10

    assert result[1] == 15_000

    assert result[2] == 2_500

    assert result[3] == Decimal("15685501.00")


def test_highest_collection_channel(db):

    result = fetch_one(
        db,
        """
        SELECT
            channel,
            collected_usd
        FROM analytics.v_channel_kpis
        WHERE cash_rank = 1
        """
    )

    assert result[0] == "Google Ads"

    assert result[1] == Decimal("3130948.00")


def test_zero_spend_protection(db):

    result = fetch_one(
        db,
        """
        SELECT
            spend_usd,
            collection_multiple
        FROM analytics.v_channel_kpis
        WHERE channel = 'Direct'
        """
    )

    assert result[0] == 0

    assert result[1] is None


def test_monthly_financial_reconciliation(db):

    result = fetch_one(
        db,
        """
        SELECT
            COUNT(*),
            SUM(invoiced_usd),
            SUM(collected_usd),
            SUM(unpaid_usd)
        FROM analytics.v_monthly_performance
        """
    )

    assert result[0] == 36

    assert result[1] == Decimal("16314001.00")

    assert result[2] == Decimal("15685501.00")

    assert result[3] == Decimal("628500.00")

    assert result[1] == result[2] + result[3]


def test_monthly_reconciliation_each_month(db):

    result = fetch_one(
        db,
        """
        SELECT COUNT(*)
        FROM analytics.v_monthly_performance
        WHERE invoiced_usd
            <> collected_usd + unpaid_usd
        """
    )

    assert result[0] == 0


def test_latest_subscription_metrics(db):

    result = fetch_one(
        db,
        """
        SELECT
            active_end,
            mrr_usd
        FROM analytics.v_subscription_month
        WHERE month = DATE '2025-12-01'
        """
    )

    assert result[0] == 1_755

    assert result[1] == Decimal("786495.00")


def test_growth_and_rolling_average(db):

    result = fetch_one(
        db,
        """
        SELECT
            collection_growth_pct,
            rolling_3m_usd
        FROM analytics.v_monthly_performance
        WHERE month = DATE '2025-12-01'
        """
    )

    assert result[0] == Decimal("0.54")

    assert result[1] == Decimal("757153.00")


def test_first_month_growth_is_null(db):

    result = fetch_one(
        db,
        """
        SELECT
            previous_usd,
            collection_growth_pct
        FROM analytics.v_monthly_performance
        ORDER BY month
        LIMIT 1
        """
    )

    assert result[0] is None

    assert result[1] is None