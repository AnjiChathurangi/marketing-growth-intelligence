"""
PostgreSQL enterprise database deployment.

Creates database schemas, relational tables,
constraints and bulk loads cleaned Parquet datasets.
"""

import re

import pandas as pd

import psycopg

from psycopg import sql

from config import settings as cfg

from src.validation.quality import (

    CLEAN,

    KEYS,

    PARENT,

    AUDIT,

    load

)


# ==========================================
# 01. Nullable database columns
# ==========================================

OPTIONAL = {

    (
        "website_sessions",
        "campaign_id"
    ),

    (
        "marketing_touchpoints",
        "campaign_id"
    ),

    (
        "marketing_touchpoints",
        "session_id"
    ),

    (
        "opportunities",
        "closed_at"
    ),

    (
        "subscriptions",
        "cancelled_at"
    )

}


# ==========================================
# 02. Database connectivity
# ==========================================

def connect(db=None, autocommit=False):

    """Create a PostgreSQL database connection."""

    return psycopg.connect(

        dbname=db or cfg.POSTGRES_DATABASE,

        host=cfg.POSTGRES_HOST,

        port=cfg.POSTGRES_PORT,

        user=cfg.POSTGRES_USER,

        password=cfg.POSTGRES_PASSWORD,

        connect_timeout=10,

        autocommit=autocommit

    )

# ==========================================
# 03. Create project database
# ==========================================

def ensure_database():

    """Create marketing database if it is missing."""

    db = cfg.POSTGRES_DATABASE

    if db != "marketing_growth_intelligence":

        raise ValueError(
            "Check POSTGRES_DATABASE in .env"
        )

    with connect(

        "postgres",

        autocommit=True

    ) as admin:

        exists = admin.execute(

            """
            SELECT 1
            FROM pg_database
            WHERE datname = %s
            """,

            (db,)

        ).fetchone()

        if not exists:

            admin.execute(

                sql.SQL(

                    "CREATE DATABASE {}"

                ).format(

                    sql.Identifier(db)

                )

            )

            print(f"Database created: {db}")

        else:

            print(f"Database already exists: {db}")


# ==========================================
# 04. PostgreSQL data type mapping
# ==========================================

def column_type(series):

    """Map Pandas data types to PostgreSQL types."""

    if series.name in {

        "date",

        "month",

        "start_date",

        "end_date"

    }:

        return "DATE"

    if pd.api.types.is_datetime64_any_dtype(
        series
    ):

        return "TIMESTAMP"

    if pd.api.types.is_bool_dtype(
        series
    ):

        return "BOOLEAN"

    if pd.api.types.is_integer_dtype(
        series
    ):

        return "BIGINT"

    if pd.api.types.is_string_dtype(
        series.dtype
    ):

        return "TEXT"

    raise TypeError(

        f"Unsupported type for "
        f"{series.name}: {series.dtype}"

    )

# ==========================================
# 05. Table deployment and data transfer
# ==========================================

def transfer(cur, name):

    """Create and populate one enterprise table."""

    df = load(CLEAN, name)

    if not all(

        re.fullmatch(

            "[a-z][a-z0-9_]*",

            col

        )

        for col in df.columns

    ):

        raise ValueError(

            f"Unexpected column in {name}"

        )

    target = f"marketing.{name}"

    definitions = []

    for col in df:

        kind = column_type(
            df[col]
        )

        if kind == "DATE":

            df[col] = pd.to_datetime(

                df[col]

            ).dt.strftime("%Y-%m-%d")

        field = f'"{col}" {kind}'

        if (name, col) not in OPTIONAL:

            field += " NOT NULL"

        parent = PARENT.get(col)

        if parent and parent != name:

            field += (

                f' REFERENCES marketing.{parent} '

                f'("{col}")'

            )

        definitions.append(field)

    pk = ", ".join(

        f'"{col}"'

        for col in KEYS[name].split()

    )

    definitions.append(

        f"PRIMARY KEY ({pk})"

    )

    cur.execute(

        f"CREATE TABLE IF NOT EXISTS {target} "

        f"({', '.join(definitions)})"

    )

    cols = ", ".join(

        f'"{col}"'

        for col in df

    )

        # --------------------------------------
    # Create temporary staging table
    # --------------------------------------

    cur.execute(

        f"CREATE TEMP TABLE incoming "

        f"(LIKE {target}) "

        f"ON COMMIT DROP"

    )

    # --------------------------------------
    # Bulk load using PostgreSQL COPY
    # --------------------------------------

    with cur.copy(

        f"COPY incoming ({cols}) "

        f"FROM STDIN WITH (FORMAT CSV)"

    ) as stream:

        for start in range(

            0,

            len(df),

            25000

        ):

            batch = df.iloc[

                start:start + 25000

            ]

            stream.write(

                batch.to_csv(

                    index=False,

                    header=False

                )

            )

        # --------------------------------------
    # Prevent conflicting concurrent loads
    # --------------------------------------

    cur.execute(

        f"LOCK TABLE {target} "

        f"IN SHARE ROW EXCLUSIVE MODE"

    )

    cur.execute(

        f"SELECT COUNT(*) FROM {target}"

    )

    count = cur.fetchone()[0]

    if count == 0:

        cur.execute(

            f"INSERT INTO {target} ({cols}) "

            f"SELECT {cols} FROM incoming"

        )

        action = "loaded"

    else:

        action = "verified"

    # --------------------------------------
    # Record count reconciliation
    # --------------------------------------

    cur.execute(

        f"SELECT COUNT(*) FROM {target}"

    )

    if cur.fetchone()[0] != len(df):

        raise ValueError(

            f"Row count mismatch in {target}"

        )

    # --------------------------------------
    # Exact record comparison
    # --------------------------------------

    cur.execute(

        f"SELECT EXISTS ("

        f"SELECT {cols} FROM incoming "

        f"EXCEPT ALL "

        f"SELECT {cols} FROM {target}"

        f")"

    )

    if cur.fetchone()[0]:

        raise ValueError(

            f"Different records in {target}"

        )

    cur.execute(

        "DROP TABLE pg_temp.incoming"

    )

    return name, len(df), action


# ==========================================
# 06. Enterprise database deployment
# ==========================================

def run(conn):

    """Deploy all marketing tables and validate."""

    with conn.cursor() as cur:

        cur.execute(

            "CREATE SCHEMA IF NOT EXISTS marketing"

        )

        cur.execute(

            "CREATE SCHEMA IF NOT EXISTS analytics"

        )

        rows = []

        print("=" * 75)

        print("IM CLOUD TECHNOLOGIES")

        print("POSTGRESQL ENTERPRISE DEPLOYMENT")

        print("=" * 75)

        for name in KEYS:

            row = transfer(

                cur,

                name

            )

            rows.append(row)

            print(

                f"{row[0]:<35}"

                f"{row[1]:>12,}"

                f"{row[2]:>15}"

            )

        # ----------------------------------
        # Financial reconciliation
        # ----------------------------------

        cur.execute("""

            SELECT

                SUM(monthly_cents),

                SUM(paid_cents),

                SUM(monthly_cents)
                    FILTER (WHERE failed)

            FROM marketing.payments

        """)

        financials = cur.fetchone()

        expected = (

            1631400100,

            1568550100,

            62850000

        )

        if financials != expected:

            raise ValueError(

                "Financial controls failed"

            )

        total_records = sum(

            row[1]

            for row in rows

        )

        if total_records != 1_366_377:

            raise ValueError(

                "Unexpected total records"

            )

        print("=" * 75)

        print(f"Tables: {len(rows)}")

        print(f"Total rows: {total_records:,}")

        print(
            f"Invoiced: ${financials[0] / 100:,.2f}"
        )

        print(
            f"Collected: ${financials[1] / 100:,.2f}"
        )

        print(
            f"Failed payments: ${financials[2] / 100:,.2f}"
        )

        print("Financial reconciliation: PASS")

        print("Record reconciliation: PASS")

        return pd.DataFrame(

            rows,

            columns=[

                "table_name",

                "rows",

                "action"

            ]

        )


# ==========================================
# 07. Execute deployment
# ==========================================

if __name__ == "__main__":

    ensure_database()

    with connect() as conn:

        report = run(conn)

    report.to_csv(

        AUDIT / "postgres_load.csv",

        index=False

    )

    print(
        f"PostgreSQL load committed: "
        f"{report.rows.sum():,}"
    )

    print("DATABASE DEPLOYMENT COMPLETED")





