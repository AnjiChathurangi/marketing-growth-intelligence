"""PostgreSQL enterprise database integration tests."""

import pytest

import pyarrow.parquet as pq

from psycopg import sql

from src.database.load_postgres import connect

from src.validation.quality import (

    CLEAN,

    KEYS

)


@pytest.fixture(scope="module")
def connection():

    with connect() as conn:

        yield conn


def scalar(connection, query, parameters=None):

    return connection.execute(

        query,

        parameters

    ).fetchone()[0]


# ==========================================
# 01. Database structure
# ==========================================

def test_database_name(connection):

    assert scalar(

        connection,

        "SELECT current_database()"

    ) == "marketing_growth_intelligence"


@pytest.mark.parametrize(

    "schema",

    [
        "marketing",
        "analytics"
    ]

)
def test_schemas(connection, schema):

    result = scalar(

        connection,

        """
        SELECT COUNT(*)
        FROM information_schema.schemata
        WHERE schema_name = %s
        """,

        (schema,)

    )

    assert result == 1


def test_table_count(connection):

    result = scalar(

        connection,

        """
        SELECT COUNT(*)

        FROM information_schema.tables

        WHERE table_schema = 'marketing'

          AND table_type = 'BASE TABLE'
        """

    )

    assert result == 25


def test_primary_key_count(connection):

    result = scalar(

        connection,

        """
        SELECT COUNT(*)

        FROM pg_constraint

        WHERE connamespace =
            'marketing'::regnamespace

        AND contype = 'p'
        """

    )

    assert result == 25


def test_foreign_key_count(connection):

    result = scalar(

        connection,

        """
        SELECT COUNT(*)

        FROM pg_constraint

        WHERE connamespace =
            'marketing'::regnamespace

        AND contype = 'f'
        """

    )

    assert result == 33


# ==========================================
# 02. Table-level row reconciliation
# ==========================================

@pytest.mark.parametrize(

    "table",

    list(KEYS)

)
def test_table_row_count(connection, table):

    metadata = pq.read_metadata(

        CLEAN / f"{table}.parquet"

    )

    expected = metadata.num_rows

    query = sql.SQL(

        "SELECT COUNT(*) FROM marketing.{}"

    ).format(

        sql.Identifier(table)

    )

    actual = scalar(

        connection,

        query

    )

    assert actual == expected


# ==========================================
# 03. Financial controls
# ==========================================

def test_total_invoiced(connection):

    assert scalar(

        connection,

        """
        SELECT SUM(monthly_cents)
        FROM marketing.payments
        """

    ) == 1_631_400_100


def test_total_collected(connection):

    assert scalar(

        connection,

        """
        SELECT SUM(paid_cents)
        FROM marketing.payments
        """

    ) == 1_568_550_100


def test_failed_payment_value(connection):

    assert scalar(

        connection,

        """
        SELECT SUM(monthly_cents)

        FROM marketing.payments

        WHERE failed
        """

    ) == 62_850_000


def test_failed_payment_logic(connection):

    assert scalar(

        connection,

        """
        SELECT COUNT(*)

        FROM marketing.payments

        WHERE failed

          AND paid_cents <> 0
        """

    ) == 0


# ==========================================
# 04. Business relationship controls
# ==========================================

def test_customer_opportunities(connection):

    assert scalar(

        connection,

        """
        SELECT COUNT(*)

        FROM marketing.customers c

        JOIN marketing.opportunities o
          ON c.opportunity_id = o.opportunity_id

        WHERE o.status <> 'won'
        """

    ) == 0


def test_lead_chronology(connection):

    assert scalar(

        connection,

        """
        SELECT COUNT(*)

        FROM marketing.opportunities o

        JOIN marketing.leads l
          ON o.lead_id = l.lead_id

        WHERE o.opened_at < l.created_at
        """

    ) == 0


def test_campaign_clicks(connection):

    assert scalar(

        connection,

        """
        SELECT COUNT(*)

        FROM marketing.campaign_daily_performance

        WHERE clicks > impressions

           OR clicks < 0
        """

    ) == 0


def test_subscription_dates(connection):

    assert scalar(

        connection,

        """
        SELECT COUNT(*)

        FROM marketing.subscriptions

        WHERE cancelled_at IS NOT NULL

          AND cancelled_at <= start_at
        """

    ) == 0


def test_payment_chronology(connection):

    assert scalar(

        connection,

        """
        SELECT COUNT(*)

        FROM marketing.payments p

        JOIN marketing.subscriptions s
          ON p.subscription_id = s.subscription_id

        WHERE p.due_at < s.start_at

           OR p.due_at >= s.cancelled_at
        """

    ) == 0


def test_experiment_balance(connection):

    assert scalar(

        connection,

        """
        SELECT COUNT(*)

        FROM (

            SELECT

                experiment_id,

                variant,

                COUNT(*) AS participants

            FROM marketing.experiment_assignments

            GROUP BY
                experiment_id,
                variant

            HAVING COUNT(*) <> 2500

        ) AS invalid_groups
        """

    ) == 0


def test_no_negative_impressions(connection):

    assert scalar(

        connection,

        """
        SELECT COUNT(*)

        FROM marketing.social_media_posts

        WHERE impressions < 0
        """

    ) == 0