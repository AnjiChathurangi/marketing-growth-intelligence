"""
Central configuration for the
Marketing Growth Intelligence Platform.
"""

import os

from datetime import date

from dotenv import load_dotenv

from config.paths import ENV_FILE


# ==========================================
# 01. Load environment variables
# ==========================================

load_dotenv(
    dotenv_path=ENV_FILE,
    override=False
)


# ==========================================
# 02. Project information
# ==========================================

PROJECT_NAME = os.getenv(
    "PROJECT_NAME",
    "Marketing Growth Intelligence Platform"
)

COMPANY_NAME = os.getenv(
    "COMPANY_NAME",
    "IM Cloud Technologies"
)

APP_ENV = os.getenv(
    "APP_ENV",
    "development"
)


# ==========================================
# 03. Data simulation configuration
# ==========================================

RANDOM_SEED = int(
    os.getenv("RANDOM_SEED", "42")
)

DATA_START_DATE = date.fromisoformat(
    os.getenv("DATA_START_DATE", "2023-01-01")
)

DATA_END_DATE = date.fromisoformat(
    os.getenv("DATA_END_DATE", "2025-12-31")
)


# ==========================================
# 04. PostgreSQL configuration
# ==========================================

POSTGRES_HOST = os.getenv(
    "POSTGRES_HOST",
    "localhost"
)

POSTGRES_PORT = int(
    os.getenv("POSTGRES_PORT", "5432")
)

POSTGRES_DATABASE = os.getenv(
    "POSTGRES_DATABASE",
    "marketing_growth_intelligence"
)

POSTGRES_USER = os.getenv(
    "POSTGRES_USER",
    "postgres"
)

POSTGRES_PASSWORD = os.getenv(
    "POSTGRES_PASSWORD",
    ""
)


# ==========================================
# 05. External service configuration
# ==========================================

GA4_PROPERTY_ID = os.getenv(
    "GA4_PROPERTY_ID", ""
)

GOOGLE_CLOUD_PROJECT = os.getenv(
    "GOOGLE_CLOUD_PROJECT", ""
)

GEMINI_API_KEY = os.getenv(
    "GEMINI_API_KEY", ""
)

ORACLE_USER = os.getenv(
    "ORACLE_USER", ""
)

ORACLE_PASSWORD = os.getenv(
    "ORACLE_PASSWORD", ""
)

ORACLE_DSN = os.getenv(
    "ORACLE_DSN", ""
)


# ==========================================
# 06. Configuration validation
# ==========================================

def validate_settings() -> None:
    """Validate core project settings."""

    if DATA_START_DATE > DATA_END_DATE:

        raise ValueError(
            "Start date cannot be after end date."
        )

    if RANDOM_SEED < 0:

        raise ValueError(
            "Random seed must be nonnegative."
        )

    if not 1 <= POSTGRES_PORT <= 65535:

        raise ValueError(
            "Invalid PostgreSQL port."
        )

    if not POSTGRES_DATABASE.strip():

        raise ValueError(
            "Database name cannot be empty."
        )


# ==========================================
# 07. Configuration verification
# ==========================================

if __name__ == "__main__":

    validate_settings()

    print("=" * 55)

    print("PROJECT CONFIGURATION")

    print("=" * 55)

    print(f"Project       : {PROJECT_NAME}")

    print(f"Company       : {COMPANY_NAME}")

    print(f"Environment   : {APP_ENV}")

    print(f"Random seed   : {RANDOM_SEED}")

    print(f"Start date    : {DATA_START_DATE}")

    print(f"End date      : {DATA_END_DATE}")

    print(f"Database      : {POSTGRES_DATABASE}")

    print(f"Database port : {POSTGRES_PORT}")

    print(
        f"Password configured: {bool(POSTGRES_PASSWORD)}"
    )

    print("=" * 55)

    print("Core configuration validation PASSED")