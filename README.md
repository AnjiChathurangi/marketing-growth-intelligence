# Marketing Growth Intelligence Platform

**IM Cloud Technologies** · B2B SaaS marketing and growth analytics simulation  
Portfolio project by **Anjana Kuruppuarachchi** | [Portfolio](https://anjichathurangi.github.io/)

An end-to-end analytical platform that converts marketing, CRM, web engagement and subscription data into validated KPIs, predictive insights, quarterly growth plans and evidence-backed management recommendations.

> IM Cloud Technologies is fictional. The local 2023–2025 business history, competitor records, experiments and Q1 2026 planning outputs are synthetic portfolio data. Google Merchandise Store GA4 and public BigQuery exercises are separate datasets; their results are not combined with the simulated business. Results are demonstration evidence, not commercial outcomes achieved for a real company.

## Project at a glance

| Release milestone | Result |
|---|---:|
| Synthetic source tables | 25 |
| Original synthetic records | 1,366,407 |
| Clean, PostgreSQL-loaded records | 1,366,377 |
| Website sessions / leads / customers | 150,000 / 15,000 / 2,500 |
| Invoiced / collected cash | USD 16,314,001 / USD 15,685,501 |
| Closing active customers / MRR (Dec 2025) | 1,755 / USD 786,495 |
| Held-out lead scoring ROC AUC | 0.66573 |
| Tests passed at the final development checkpoint | 671 |
| Power BI report / Streamlit dashboard | 10 pages each |
| Gemini recommendations | 8 validated, human-reviewed actions |

All counts and model metrics above are from the completed local simulation and reported verification runs. Reproduce the release checks using the commands below.

## Business questions

- Which acquisition channels contribute most to collected cash relative to marketing investment?
- Where do potential customers abandon the journey, and how do conversion rates differ by device?
- How sensitive is channel credit to attribution rules?
- Which SaaS cohorts, segments and failed invoices merit attention?
- Which experiments justify a controlled rollout after multiple-testing correction?
- How can limited sales capacity be prioritized using predictive lead scores?
- What is a defensible quarterly forecast, and how can a fixed marketing budget be reallocated?
- Which historical patterns warrant investigation, and how can management receive a consistent review briefing?

## Architecture

```mermaid
flowchart LR
    subgraph external["Separate analytics practice"]
        GA["GA4 demo"]
        BQ["BigQuery public GA4 export"]
        ORA["Oracle FreeSQL / PL/SQL"]
    end
    subgraph local["IM Cloud synthetic simulation"]
        GEN["25 source tables"]
        RAW["Raw extracts"]
        DQ["Validate, correct and quarantine"]
        PG["PostgreSQL marketing + analytics"]
        PY["Python descriptive and predictive analytics"]
        CSV["Analytical CSV exports and local model artifacts"]
        GEN --> RAW --> DQ --> PG --> PY --> CSV
    end
    GA --> BX["Separate public-demo reports"]
    BQ --> BX
    ORA --> OX["Separate Oracle SQL exercises"]
    CSV --> BI["Power BI / Looker Studio / Streamlit"]
    CSV --> API["Local FastAPI reporting"]
    BX --> BI
    API --> BR["Saved management briefing"]
    API --> AI["Rules adviser / optional Gemini"]
    BR --> AI
    AI --> REV["Human review: JSON + Markdown"]
    N8N["n8n workflow definition"] -. "Runtime schedule deferred" .-> API
```

## Technology

| Layer | Tools and methods |
|---|---|
| Data engineering | Python 3.12, pandas, Parquet/pyarrow, PostgreSQL, psycopg, transactional loading, data-quality reconciliation |
| SQL and analytics | PostgreSQL SQL views, joins, aggregations, CTEs, window functions; BigQuery SQL on public GA4; Oracle SQL/PLSQL in FreeSQL |
| Web and growth analytics | GA4 acquisition, event and funnel analysis; UTM tagging; customer journey, channel attribution, SaaS and digital marketing |
| Statistics and ML | A/B testing, two-proportion Z-tests, Holm adjustment, temporal feature engineering, scikit-learn, XGBoost, SHAP, anomaly/risk detection |
| Planning | Expanding-window backtesting, naive/seasonal/moving-average/trend baselines, constrained budget reallocation and scenario analysis |
| BI and delivery | Power BI Desktop (DAX, Power Query), Looker Studio PDF, Streamlit, Plotly, FastAPI, JSON/Markdown reports |
| Automation and AI | Importable n8n workflow, offline rules adviser, Google GenAI SDK / Gemini structured ranking with validation |
| Engineering quality | Git, reproducible generation, pytest, warning-strict tests, reconciliation and release validation |

## Results and decisions

| Evidence | Management interpretation |
|---|---|
| Email accounted for 18.90% of collections and 4.15% of marketing spend | Investigate growth potential; historical credit is not incremental revenue. |
| Desktop lead-to-customer rate 19.74%; mobile 12.39% | Investigate mobile experience and lead mix with controlled tests. |
| Form length, FAQ and hero copy were significant after Holm adjustment | Candidate variants for staged rollout; not evidence of realized rollout uplift. |
| XGBoost test ROC AUC 0.66573; top-20% sales queue lift 1.638 | Useful but moderate ranking signal; capacity policy identified 120 of 367 held-out customers and missed 247. |
| Q1 2026 collected-cash base forecast USD 2,418,827.54 | Forecast scenario, not actual 2026 revenue. |
| Fixed budget USD 72,337.02; scenario reallocation USD 3,555.62 | Estimated +47.50 leads and +7.67 customers; validate marginal response in a pilot. |
| Two flagged historical monitoring months, 81 budget violations | Investigate causes and add spend controls; not live incidents. |
| Gemini ranked eight locally generated actions with zero validation notices | Human decision support; it does not execute changes or invent new evidence. |

## Repository layout

```text
config/                     Configuration and paths
data/                       Source, external, clean, quarantined and feature data
database/postgresql/        SQL schemas, tables, views and analytical logic
database/oracle/            Oracle SQL and PL/SQL exercises
database/bigquery/          Public GA4 SQL exercises
src/data_generation/        Synthetic business, journey and marketing generation
src/validation/             Data quality and release validation
src/database/               PostgreSQL loading
src/analytics/              Descriptive, journey, SaaS and growth analytics
src/attribution/            Multi-touch attribution
src/experimentation/        Statistical tests and sample planning
src/features/               Temporal feature engineering
src/machine_learning/       Lead scoring, explainability and anomaly detection
src/forecasting/            Time-series backtests and forecast scenarios
src/optimization/           Budget optimization
src/automation/             Reporting API
src/ai/                     Evidence-based growth adviser
application/                Streamlit application and report service
dashboards/power_bi/         Completed Power BI report
dashboards/looker_studio/    Looker Studio export
workflows/n8n/               Briefing workflow definition
models/                     Generated model artifacts and configurations
reports/                    Generated analytical and management outputs
tests/                      Automated tests
docs/                       Technical, business and career documentation
```

Generated data, reports, model binaries and local credentials may be excluded by Git. A clone must regenerate required exports or receive a permitted aggregate snapshot before the dashboard can show data.

## Run the project locally (Windows / PowerShell)

### 1. Environment

Open the repository in VS Code. For a fresh clone:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Retain the project's tested dependency versions; review `requirements.txt` before updating. Do not commit `.venv`, real `.env` files, API keys, database passwords, portable Node distributions or npm caches. If activation is restricted, invoke `.venv\Scripts\python.exe` directly instead of changing system-wide execution policy.

### 2. Rebuild analytical data if necessary

Configure the existing project settings for a **local PostgreSQL** database named `marketing_growth_intelligence`. Use the existing environment-variable configuration, not hard-coded credentials. A fresh rebuild is an explicit operation: inspect data-generation and loading configuration before running it; do not overwrite an unrelated database.

```powershell
python -m src.data_generation.marketing_core
python -m src.data_generation.journey
python -m src.data_generation.growth
python -m src.validation.quality
python -m src.database.load_postgres
```

Apply the numbered PostgreSQL analytical SQL views in dependency order. Inspect the existing files first, then execute them against the simulation database through pgAdmin or the PostgreSQL client. The views are separate from the Oracle and BigQuery exercises.

```powershell
Get-ChildItem database\postgresql\views -File | Sort-Object Name
```

Run the analytical modules in their dependency order (data analysis, journey, attribution, SaaS, digital marketing, experiments, feature engineering, lead-model training/evaluation/prediction, forecasting, anomaly detection, optimization, growth plan). See [the project guide](docs/technical/PROJECT_GUIDE.md). For an already completed local project, skip this costly rebuild.

### 3. Dashboard and reporting API

```powershell
python -m application.services.report_service
python -m streamlit run application/app.py
```

Open the local Streamlit URL displayed in the terminal. It reads existing report exports; it does not retrain models automatically.

In a second PowerShell terminal with the environment active:

```powershell
python -m uvicorn src.automation.reporting_api:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs`, or from another terminal:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/health"
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/briefings" -Method Post -Headers @{"X-IMCloud-Client"="n8n"}
```

The API is for localhost use. The client header is a request marker, not real authentication. Do not expose this service to the public internet unchanged.

### 4. Growth adviser

The offline rules provider needs no external calls:

```powershell
python -W error -m src.ai.growth_advisor --provider rules
```

Optional Gemini mode was successfully exercised locally with `gemini-3.8-flash`. Install the project's Google GenAI dependency if needed. Create your own API key and configure it privately as `GEMINI_API_KEY` in the current PowerShell process. Select a model available to your API project and verify quota/billing before invoking Gemini.

```powershell
python -W error -m src.ai.growth_advisor --provider gemini --model gemini-3.8-flash
```

Only aggregate synthetic findings and action identifiers are sent. Gemini returns an ordering of pre-existing actions, validated as a complete, duplicate-free permutation. The original numeric findings, targets and pending measured results are preserved. Output is generated in `reports/management/ai_recommendations/`.

### 5. Validate the release

```powershell
python -m pytest -q -W error
python -W error -m src.validation.final_project_validation --run-tests
```

The final validator compares the fixed simulation to known release controls, checks saved deliverables, and writes a dated JSON report under `reports/management/final_validation/`. It does not rerun the data generation pipeline, contact Gemini, or change PostgreSQL. It uses local files and the historical deployment audit; it is not a live production monitoring probe.

## BI deliverables

- **Power BI:** Open the completed PBIX under `dashboards/power_bi/`. The report has ten pages, a DAX model, and selected static analytical snapshot panels. The underlying data is from the simulation; refresh requires valid local data source paths and credentials.
- **Looker Studio:** See the exported PDF under `dashboards/looker_studio/`. The PDF is a snapshot rather than a live hosted report.
- **Streamlit:** Ten navigational pages provide interactive analysis of the generated reports; report health identifies missing/invalid exports.

## Verification boundaries and next steps

- The PostgreSQL load, Oracle FreeSQL exercises, BigQuery queries, BI reports, local reporting API and live Gemini connection were exercised during development.
- The n8n workflow definition is included and the underlying briefing endpoint was verified directly. Import/execution of the workflow inside n8n and scheduled operation remain to be verified. The optional portable-Node launcher encountered download errors on Windows during setup; use an existing supported Node installation when testing later. No unattended production scheduling is claimed.
- The 2023–2025 history and Q1 2026 plans are a fixed synthetic teaching simulation; they are not current business forecasts.
- Model performance, statistical uplift and reallocation results reflect simulated data and held-out analysis. No real revenue growth, customer conversion, payment recovery or campaign changes are claimed.
- Additional production work would include credential management, access controls, live data connectors, observability, drift monitoring, deployed scheduling and controlled experiments.

## Documentation

- [Project and technical guide](docs/technical/PROJECT_GUIDE.md)
- [KPI and metric dictionary](docs/business/KPI_DICTIONARY.md)
- [Career and interview guide](docs/business/CAREER_GUIDE.md)
- Local validation evidence: `reports/management/final_validation/`

