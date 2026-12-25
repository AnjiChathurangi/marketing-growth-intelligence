"""
Centralized filesystem paths for the
Marketing Growth Intelligence Platform.
"""

from pathlib import Path


# ==========================================
# 01. Project root
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent


# ==========================================
# 02. Main directories
# ==========================================

CONFIG_DIR = PROJECT_ROOT / "config"

DATA_DIR = PROJECT_ROOT / "data"

DATABASE_DIR = PROJECT_ROOT / "database"

SRC_DIR = PROJECT_ROOT / "src"

NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"

MODELS_DIR = PROJECT_ROOT / "models"

DASHBOARDS_DIR = PROJECT_ROOT / "dashboards"

REPORTS_DIR = PROJECT_ROOT / "reports"

DOCS_DIR = PROJECT_ROOT / "docs"

LOGS_DIR = PROJECT_ROOT / "logs"


# ==========================================
# 03. Data directories
# ==========================================

RAW_DIR = DATA_DIR / "raw"

EXTRACTS_DIR = RAW_DIR / "extracts"

EXTERNAL_DIR = DATA_DIR / "external"

REFERENCE_DIR = DATA_DIR / "reference"

SYNTHETIC_DIR = DATA_DIR / "synthetic"

PROCESSED_DIR = DATA_DIR / "processed"

QUARANTINE_DIR = DATA_DIR / "quarantine"


# ==========================================
# 04. External data
# ==========================================

GA4_DIR = EXTERNAL_DIR / "ga4"

BIGQUERY_DIR = EXTERNAL_DIR / "bigquery"

MARKET_DIR = EXTERNAL_DIR / "market"


# ==========================================
# 05. Processed data
# ==========================================

VALIDATION_DIR = PROCESSED_DIR / "validation"

ANALYTICS_DIR = PROCESSED_DIR / "analytics"

FEATURES_DIR = PROCESSED_DIR / "features"


# ==========================================
# 06. Model directories
# ==========================================

LEAD_MODEL_DIR = MODELS_DIR / "lead_scoring"

FORECAST_MODEL_DIR = MODELS_DIR / "forecasting"

ANOMALY_MODEL_DIR = MODELS_DIR / "anomaly_detection"


# ==========================================
# 07. Report directories
# ==========================================

ANALYTICS_REPORT_DIR = REPORTS_DIR / "analytics"

EXPERIMENT_REPORT_DIR = REPORTS_DIR / "experiments"

MODEL_REPORT_DIR = REPORTS_DIR / "models"

FORECAST_REPORT_DIR = REPORTS_DIR / "forecasting"

MANAGEMENT_REPORT_DIR = REPORTS_DIR / "management"


# ==========================================
# 08. Environment file
# ==========================================

ENV_FILE = PROJECT_ROOT / ".env"


# ==========================================
# 09. Directory initialization
# ==========================================

def create_project_directories() -> None:
    """Create required runtime directories if missing."""

    directories = [

        EXTRACTS_DIR,
        REFERENCE_DIR,
        SYNTHETIC_DIR,
        QUARANTINE_DIR,

        GA4_DIR,
        BIGQUERY_DIR,
        MARKET_DIR,

        VALIDATION_DIR,
        ANALYTICS_DIR,
        FEATURES_DIR,

        LEAD_MODEL_DIR,
        FORECAST_MODEL_DIR,
        ANOMALY_MODEL_DIR,

        ANALYTICS_REPORT_DIR,
        EXPERIMENT_REPORT_DIR,
        MODEL_REPORT_DIR,
        FORECAST_REPORT_DIR,
        MANAGEMENT_REPORT_DIR,

        LOGS_DIR,

    ]

    for directory in directories:

        directory.mkdir(
            parents=True,
            exist_ok=True
        )


# ==========================================
# 10. Direct execution
# ==========================================

if __name__ == "__main__":

    create_project_directories()

    print(f"Project root: {PROJECT_ROOT}")

    print(f"Data directory: {DATA_DIR}")

    print(f"Reports directory: {REPORTS_DIR}")

    print("Project directories initialized successfully.")