# Career and Interview Guide — Marketing Growth Intelligence

**Anjana Kuruppuarachchi | BSc (Hons) IT, Data Science specialization**

## 1. Position the project honestly

This is a hands-on enterprise-style portfolio simulation of an end-to-end marketing analytics system for a fictional B2B SaaS company. The project demonstrates skills relevant to a growth/marketing data analyst vacancy, such as the Codimite Associate Data Analyst opportunity discussed during planning. It does not constitute employment at IM Cloud or commercially deployed work.

Use two distinct kinds of achievements:

- Concrete implementation and validation evidence: 25 tables, 1.36 million clean rows, automated reports, ten-page BI dashboards, predictive tests, 671 passing automated tests and a live Gemini ranking call.
- Simulated findings and recommendations: conversion, collections, forecasts, budget scenarios and experiment results. Do not present them as real business improvements or actual earnings.

## 2. Copy-ready project description

**Marketing Growth Intelligence Platform | Python, SQL, PostgreSQL, GA4, BigQuery, Power BI, XGBoost, FastAPI, Gemini**

Developed an end-to-end marketing analytics portfolio platform using 25 relational tables and 1.36M+ validated synthetic B2B SaaS records. Implemented customer journey analytics, five multi-touch attribution models, SaaS revenue and churn analysis, digital marketing KPIs and statistically validated growth experiments. Built time-ordered lead scoring, SHAP explanations, multi-KPI forecasting, anomaly detection and budget optimization. Delivered Power BI, Looker Studio and Streamlit reports with a localhost FastAPI reporting service and evidence-grounded Gemini recommendation ranking. Validated the implementation using 671 automated tests.

### Two-page CV version (choose 2–3 bullets)

- Built an enterprise-style marketing intelligence platform using Python, PostgreSQL and 1.36M+ validated synthetic records across 25 tables; implemented funnel, multi-touch attribution, CRM/SaaS and growth analytics.
- Developed XGBoost lead scoring with temporal validation and SHAP (held-out ROC AUC 0.666, top-20% ranking lift 1.64); evaluated quarterly forecasting and constrained marketing budget scenarios.
- Delivered ten-page Power BI and Streamlit dashboards, Looker Studio reporting, FastAPI management briefings and validated Gemini recommendation ranking; passed 671 automated tests.

Optional SQL-focused variant: Add Oracle SQL/PLSQL exercises and BigQuery public GA4 analysis separately if the vacancy emphasizes those platforms.

### LinkedIn / portfolio description

An end-to-end growth intelligence portfolio project for a fictional B2B SaaS company. I designed and validated a relational simulation, built PostgreSQL analytics, implemented marketing funnels, attribution, SaaS and digital-channel KPIs, and evaluated experiments and predictive models. The platform includes Power BI and Streamlit dashboards, quarterly forecast and budget scenarios, a local reporting API, and Gemini-assisted prioritization of evidence-backed management recommendations. GA4, BigQuery and Oracle FreeSQL exercises provide separate practical experience. The project includes 671 passing automated tests; business outcomes are simulated, and n8n scheduling is a deferred verification task.

## 3. Skill alignment with associate data analyst work

This matrix reflects the project objectives discussed during vacancy preparation. Check the current job advertisement for exact criteria; do not claim any unverified requirement or experience.

| Skill area | Evidence from this project | Interview-ready point |
|---|---|---|
| SQL / relational data | PostgreSQL load of 25 tables; CTEs, joins, grouped measures, window functions, views; Oracle SQL/PLSQL practice | Explain join fan-out, grain, primary/foreign keys and reconciliation. |
| Web and marketing analytics | GA4 acquisition/events/funnels/UTM; public BigQuery event analysis | Distinguish session, user and event grain; explain missing attribution data. |
| Data preparation | Raw/clean/quarantine pipeline; 60 corrections, 25 duplicates, 30 quarantined | Show why corrections preserve row count and why validation matters. |
| Python analytical workflow | pandas, Parquet, weighted stats, reproducible scripts | Explain dataframes, grouping, missing values, safe division and test design. |
| KPI reporting | Power BI, Looker Studio and Streamlit | Show executive overview, funnel, channel and recurring-revenue pages. |
| Statistical growth analysis | Ten A/B experiments, 50,000 assignments, three Holm-significant candidates | Distinguish p-values, effect size, multiple-testing correction and rollout. |
| ML/predictive analysis | XGBoost, temporal partitions, SHAP, lead ranking and anomaly monitoring | Explain why moderate AUC can still help resource prioritization. |
| Forecasting/planning | Four baseline models, 36 months, time-ordered backtests and held-out quarter | Be honest about customer/session models underperforming naive. |
| API/automation | Local FastAPI, briefing reports, n8n JSON | Explain HTTP request and response; n8n schedule is not verified. |
| AI-assisted decision support | Live Gemini structured ranking plus offline fallback | LLM only ranks verified actions; local code validates exact IDs and numerical evidence. |
| Communication | Findings, reasons, recommendations, targets, actions and measured results | Explain who owns the review and how actual impact would be measured. |

## 4. The 90-second interview explanation

I built an end-to-end marketing analytics portfolio platform for a fictional B2B SaaS company. The objective was to connect acquisition, web behavior, CRM and subscription data, evaluate business performance and recommend evidence-backed growth actions.

I generated 25 related tables with more than 1.36 million records and developed a data-quality pipeline that corrected, quarantined and reconciled them before loading PostgreSQL. SQL views and Python modules supported customer funnels, multi-touch attribution, SaaS metrics, digital marketing and statistical experiments.

For predictive analytics, I trained a lead scoring model using time-ordered validation to prevent temporal leakage. XGBoost achieved a held-out ROC AUC of approximately 0.666. Reviewing the top 20% of leads produced roughly 1.64 times the random-selection conversion rate. I also compared forecasting baselines with expanding-window backtests and tested constrained budget allocation scenarios.

Finally, I delivered Power BI, Looker Studio and Streamlit reports, a FastAPI briefing service and a Gemini-assisted recommendation adviser that retains validated business facts. The project passed 671 automated tests. The operational results are simulated, and the n8n scheduled workflow remains a future production-verification step.

## 5. High-priority interview questions

### Why did you use synthetic data?

It allowed me to model an entire business lifecycle, control the seed, reproduce outcomes, and deliberately inject data-quality issues. I used public GA4/BigQuery exercises separately to practice real event-data analysis. Synthetic data can be simpler and less noisy than real business data; external validity is limited.

### How did you ensure the database and data were reliable?

I checked keys and relationships, normalized invalid fields, removed duplicates, quarantined invalid records, and reconciled counts and integer-cent payment amounts. The clean dataset contained 1,366,377 rows, with matching PostgreSQL load evidence. I used tests and reconciliation before deriving management metrics.

### How did you determine the best channel?

I compared acquisition volume, weighted efficiency, customer outcomes and multiple attribution models, not just raw revenue. For example, email's recorded collection share exceeded its spend share. This suggested investigation rather than proving incremental value.

### What is the difference between attribution and causation?

Attribution allocates existing business credit to touchpoints according to a rule. Causal incrementality asks what would have happened without the marketing action. A randomized experiment or a defensible causal design is required to estimate incremental impact.

### Why was conversion validation more important than accuracy?

Conversion is imbalanced. Selecting the highest-scoring leads within sales capacity is a ranking decision. ROC AUC, average precision, calibration and precision/recall at capacity describe that tradeoff better than aggregate accuracy. The model missed many converters, so lower-priority leads should not be automatically discarded.

### How did you avoid data leakage?

I restricted features to information known before prediction, kept IDs and target outcomes out of the feature set, separated train/validation/test chronologically, enforced label maturity and fitted preprocessing only on training data. Pending leads were never used to evaluate labeled model performance.

### Why not choose the most complex forecasting model?

The data contains only 36 monthly points. I compared simple naive, moving-average, seasonal and trend models using time-ordered backtests. The held-out quarter exposed weak customer/session models. Simpler baselines and transparent errors are defensible when data is limited.

### Why use Holm adjustment?

Testing ten hypotheses increases the probability of a false positive. Holm adjustment controls family-wise error across the test family. Five raw significant results became three adjusted candidates. The candidates still require guardrail monitoring and a controlled rollout.

### What's the distinction between MRR and revenue?

MRR is the monthly recurring subscription value at a point in time. It should not be summed as if it were cash flow across months. Invoicing, cash collection and accounting revenue recognition are separate concepts. The project used recorded billing and cash, not a full accounting revenue recognition model.

### How did you use Gemini without hallucinating metrics?

The local rules generate evidence-backed actions first. Gemini receives aggregate synthetic findings and ranks action IDs. Python rejects responses that are not a complete unique permutation. Numerical evidence and proposed targets remain unchanged. All actual measured intervention results are pending and humans must approve any action.

### What would you improve before production?

Connect authorized live data, preserve governance over customer information, implement role-based access, monitor data/model drift, validate live scheduling and alert delivery, add incident handling, and design real experiments. The current reporting API is intentionally localhost-only.

## 6. Five-minute demonstration order

1. **Overview:** 150,000 sessions, 15,000 leads, 6,000 opportunities and 2,500 acquired customers; explain synthetic scope.
2. **Data quality:** Show one quality audit and invoice/collection reconciliation.
3. **Decision example:** Compare email's spend and collection shares, then review the attribution sensitivity.
4. **Prediction:** Show capacity lift, precision/recall and SHAP; explain limitations.
5. **Forecast and experiment:** Show Q1 2026 simulated scenario and a candidate experiment, with held-out caveats.
6. **Automation and AI:** Show the generated briefing and Gemini-ranked actions, explicitly noting n8n scheduled runtime is deferred.
7. **Quality:** Show the recorded test results and release validation report.

## 7. Portfolio screenshots checklist

Use the named files only if you capture them from your own working application. Do not paste credentials, personal data, API keys, profiles or tokens into screenshots.

- Power BI executive overview and one attribution/funnel page
- One Streamlit model or forecasting page
- Experiment results and SHAP explanation
- FastAPI Swagger documentation or successfully generated briefing
- Gemini recommendation output with pending measured results
- Test terminal and final release summary

Store selected screenshots in `docs/screenshots/` and link the verified paths in README after capturing them. Original dashboard visuals and actual run outputs are stronger evidence than decorative mockups.

## 8. Remaining learning / production gap

- Rehearse SQL independently: write a window-function example, weighted conversion aggregation and grain-safe payment join.
- Reproduce two KPI calculations by hand and articulate the denominator.
- Practice reading a diagnostic graph and explaining one recommendation in plain language.
- Be prepared to explain why estimated budget uplift, predictive lift and actual intervention impact are different.
- Validate the n8n workflow in a running local instance when time permits, and document the import, manual run and schedule evidence; do not infer this from the working API.

