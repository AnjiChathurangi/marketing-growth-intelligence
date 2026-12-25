# IM Cloud Technologies | Marketing & Growth Intelligence

Day 1 starter for a fictional B2B technology company. All local figures are simulated USD examples. No paid services, external packages, passwords or database installations are needed for this checkpoint.

## Start on Windows

Extract into a fresh folder. Open that folder in Antigravity. In PowerShell at the folder containing this README, run each command in order.

```powershell
git init
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m src.campaigns
```

If the py launcher is missing, check python --version and use python -m venv .venv with Python 3.12. Calling the environment's Python directly avoids activation issues.

## Study order

1. Read docs/business_requirements.md. Predict which channel wins before opening the code.
2. Inspect data/sample/campaigns.csv and calculate the five metrics by hand.
3. Read src/campaigns.py and compare reports/channel_kpis.csv with your calculations.
4. Read docs/lesson_01.md and try the practice question.
5. After the Python checkpoint, database/oracle/01_roas.sql repeats the calculation in PL/SQL. database/bigquery/01_events.sql is a separate Google Analytics exercise. Neither SQL file is needed for the Python tests.

## Save a local checkpoint

Run git status --short and review the file list before committing. Generated reports and virtual environments are ignored.

```powershell
git add README.md .gitignore data/sample docs src tests database
git commit -m "Compare acquisition costs and validate channel metrics"
```

## Five-day path

1. Foundations, GA4 and BigQuery exploration, synthetic data design and PostgreSQL.
2. Oracle SQL and PL/SQL, funnels, attribution and CRM.
3. SEO, experimentation, lead scoring and anomaly detection.
4. Forecasting, budget allocation and dashboards.
5. Automation, executive recommendations and portfolio delivery.

Only the initial checkpoint and two introductory SQL scripts are included here.
