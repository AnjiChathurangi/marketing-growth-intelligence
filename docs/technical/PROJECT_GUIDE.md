# Technical and Business Project Guide

**Marketing Growth Intelligence Platform | IM Cloud Technologies**

## 1. What problem does this project solve?

A fictional B2B technology/SaaS business needs to decide how to attract qualified prospects, convert them into paying customers, retain recurring subscriptions and allocate a limited marketing budget. The platform converts disconnected activity, finance and CRM data into consistent metrics, statistical evidence and management actions.

The project has two separate kinds of evidence:

- Public/demo web analytics practice: Google Merchandise Store GA4, public event-level BigQuery data and separate Oracle SQL/PLSQL exercises.
- The fictional IM Cloud simulation: deterministic 2023–2025 business history with Q1 2026 forecast and planning scenarios. No private company data or commercial outcomes.

## 2. Data lineage and grains

| Entity/group | Grain | Purpose |
|---|---|---|
| Marketing channels, services, sales representatives, companies | One entity | Shared dimensions and company/service context |
| Campaigns; budgets; campaign daily performance | One campaign; channel-month; campaign-day | Spend, activity, efficiency and resource planning |
| Visitors; website sessions; website events | One visitor; session; event | Acquisition, navigation and behavioral funnel |
| Leads; opportunities; customers | One lead; opportunity; acquired customer | Qualification, pipeline and conversion |
| Subscriptions; payments | One subscription; invoice/payment record | MRR, churn, collection and payment reconciliation |
| Marketing touchpoints | One interaction | Attribution paths and pre-conversion engagement |
| Email campaigns/interactions | One campaign; email-lead | Delivery, engagement and click metrics |
| SEO keywords/daily performance | One keyword; keyword-day | Visibility and click-through analysis |
| Social posts | One post | Platform/content engagement |
| Competitors/competitor metrics | One rival; rival-day | Simulated competitive tracking |
| Experiments/assignments | One experiment; experiment-visitor | Randomized variant comparison |

Joined measures must preserve the correct grain. For example, joining all events to all payment rows by customer can multiply financial totals. Aggregate each fact at a suitable grain before joining, or use appropriate relational keys and validated SQL views.

## 3. Learning and implementation sequence

The following sequence groups the completed activities by technique rather than inventing historical subsection numbers. Phases 20–25 are the confirmed dashboard, automation, AI and release stages.

| Area | What was implemented | Technique / why it matters |
|---|---|---|
| Foundations | Project structure, simple campaign metrics and baseline tests | Python modules, reproducibility, safe division, weighted metrics |
| GA4 | Acquisition dimensions, traffic, events, landing pages, device funnels and UTM tagging | Scope-aware analytics; reconciliation of report totals rather than silently fixing discrepancies |
| BigQuery | Dataset and parameter profiling, daily/monthly acquisition, devices, products and sequential funnel queries | Event parameters, UNNEST, CTEs, aggregation, windows; event/session/user distinctions |
| Synthetic marketing core | Channel, service, company, campaign and daily marketing observations | Reproducible relational data generation and controlled simulation |
| CRM and journey simulation | Visitors, sessions, events, leads, opportunities, customers, subscriptions, payments and touchpoints | Consistent relationships and lifecycle logic |
| Marketing intelligence | Email, SEO, social, competitors and experiments | Multiple grains, engagement metrics and controlled variant assignments |
| Data engineering and quality | Source extracts, injected defects, clean/quarantined records, audits | Data cleaning, PK/FK integrity, reconciliation and Parquet |
| PostgreSQL deployment | Loaded/verified 25 clean tables and created analytical views | Transactions, COPY/relational constraints, indexes/views and SQL checks |
| Oracle FreeSQL | SQL and PL/SQL scripts, anonymous blocks, functions, procedures, package spec/body, cursors, triggers, transactions and bulk processing | Oracle programming, reusable business logic and database-side validation; separate practice deployment |
| Exploratory data analysis | Channel efficiency, correlations, month changes, seasonality, devices, chart exports | Descriptive statistics, weighted KPIs, non-causal interpretation |
| Customer journey | Sequential journey, device and pricing behavior, bottlenecks, growth scenarios | Funnel denominator selection, timing and conversion stages |
| Attribution | First-touch, last-touch, linear, time-decay and position-based models | Fractional credit and financial reconciliation, attribution sensitivity |
| CRM and SaaS | MRR/ARR, churn, retention cohorts, customer value, CAC and failed payments | Stock versus flow, cohorts and revenue economics |
| Digital and competition | Email, SEO, social content and rival benchmarking | Weighted rates, high-impression/low-CTR opportunities, tracked-share boundaries |
| Experiments | A/B analysis, confidence intervals, Holm correction, power/sample planning | Multiple-hypothesis control and measured versus proposed outcomes |
| Temporal feature engineering | Pre-conversion feature allowlist, separate training/validation/test/pending partitions | Leakage prevention, chronological splits and training-only preprocessing |
| Lead scoring | Baselines, XGBoost selection, probability evaluation, capacity policy and SHAP | Ranking, discrimination, calibration, explainability and decision constraints |
| Time-series forecasting | Six KPIs, four models, expanding-window backtesting, held-out quarter, scenarios | Time-ordered validation, benchmark comparison and uncertainty |
| Risk and optimization | Anomaly detection, budget violations, constrained reallocation, management plan | Historical monitoring, sensitivity, constrained scenarios and review guardrails |
| Phase 20 | Power BI semantic model and ten-page report | Power Query, DAX, date relationships, visual communication and reconciliation |
| Phase 21 | Looker Studio report/export | Web-based BI, date fields and cross-tool communication |
| Phase 22 | Ten-page Streamlit application | Cached report loading, filter/visual presentation, report-health validation |
| Phase 23 | FastAPI and n8n-compatible daily briefing | Local endpoints, JSON contracts and deterministic review routing; actual n8n schedule deferred |
| Phase 24 | Offline and Gemini-ranked recommendations | Evidence-grounded structured output, unique-ID validation, human approval |
| Phase 25 | Release documentation, fixed-data controls and tests | Reproducibility, verification, scope disclosure and professional presentation |

## 4. Data-quality and database release controls

Original source: 25 tables, 1,366,407 records. Testing deliberately added 25 duplicate rows, resulting in 1,366,432 raw extract records.

| Audit stage | Count |
|---|---:|
| Raw rows | 1,366,432 |
| Duplicate rows removed | 25 |
| Existing rows corrected | 60 |
| Invalid rows quarantined | 30 |
| Clean rows | 1,366,377 |

Corrected rows remain in the dataset; they are not subtracted. Thus raw = clean + removed duplicates + quarantined. Original and clean integrity checks each reported 59 passing checks. PostgreSQL load reported 25 verified tables and 1,366,377 records.

The payment ledger uses integer cents for exact reconciliation: 16,314,001 USD billed = 15,685,501 USD collected + 628,500 USD failed/unpaid. Financial checks are necessary before presenting any downstream attribution or growth scenario.

## 5. What the analytical findings mean

### Marketing and journey

Email represented 18.90% of historical collected cash but 4.15% of recorded spend. This is an opportunity signal, not causal evidence to move the entire budget into email. Direct has no recorded spend; do not calculate an infinite CAC or collection multiple.

The simulated journey comprised 150,000 sessions, 22,992 demo requests, 15,000 leads, 6,000 opportunities and 2,500 customers. Overall session-to-customer conversion was 1.67%. The largest early bottleneck was View Service to Request Demo (15.33% progressed). Desktop lead conversion (19.74%) exceeded mobile (12.39%). Pricing behavior was also associated with conversion, but the comparison does not establish causality.

### Attribution

Five models reconcile total collected cash to 15,685,501 USD (within rounding). First-touch and last-touch assign all credit to one eligible touch; linear divides credit equally; time-decay favors more recent touches; position-based weights first and last touches more strongly. Organic Search had a 294,096 USD first-versus-last difference. Attribution measures allocation of credit, not causal incrementality.

### SaaS and CRM

At December 2025, 1,755 active customers generated 786,495 USD MRR; annualized run-rate was 9,437,940 USD. Monthly customer churn was about 2.72%, and reported NRR was about 96.83%. These are closing-period metrics, not totals across all months. Cohort retention must use eligible observed cohorts; avoid treating not-yet-observed periods as churn.

The estimated CLV using assumed 75% gross margin and weighted churn was illustrative, not a realized lifetime value. Customer acquisition cost includes recorded marketing spend only, not full sales and service costs. A 25% recovery assumption on 628,500 USD failed invoices yields a hypothetical 157,125 USD gross recovery.

### Digital channels

Email delivery was 96.97%; open rate 34.83% and CTR 5.60% used delivered-email denominators. SEO aggregate CTR was 1.61% (54,831 clicks / 3,408,500 impressions). High-impression low-CTR keyword candidates are hypotheses to test with improved metadata or content. The ten simulated rivals' tracked traffic share is only share within the tracked peer set, not true industry market share.

### Experiments

Ten experiments, 50,000 assignments. Five unadjusted significant results became three significant after Holm adjustment: form length (+4.28 percentage points), FAQ (+3.72 pp), hero copy (+2.60 pp). Use rollout candidates only with guardrails and adequate sample planning. Report the raw rate difference and relative lift distinctly. Confidence intervals in exported experiment analysis describe sampling uncertainty; do not equate a test's uplift with a guaranteed future outcome.

## 6. Predictive lead scoring and explanation

- Dataset: 15,000 leads; training 9,044; validation 1,990; test 2,084; temporal gap 1,267; pending 615.
- 10 raw features became 33 transformed features. Use features available before the decision time, enforce an allowlist, and fit preprocessing on training data only.
- XGBoost was the selected model. Compare discrimination and probability quality rather than relying only on accuracy in an imbalanced task.
- Validation ROC AUC 0.64536; held-out test ROC AUC 0.66573; test average precision 0.26074; Brier score 0.13842. This is moderate ranking performance, not near-perfect prediction.
- On validation, sigmoid calibration did not improve Brier score (0.135001 versus original 0.134888), so original probabilities were retained. Model selection/configuration was frozen before the held-out test.
- With capacity fixed to the top 20% of the 2,084 test leads, the model selected 416. It identified 120 of 367 actual customers, versus about 73.26 expected by random selection at the same capacity. Precision 28.85%, recall 32.70%, lift 1.638. There were 247 missed customers; do not automate rejection of low-priority leads.
- Pending scores: 123 high, 184 medium, 308 low. These are prioritization labels, not conversions. SHAP contributions were largest for pricing views (52.15% of mean absolute grouped contributions), device (26.71%) and channel (13.67%). SHAP describes model behavior, not causal influence.

## 7. Forecasting, anomaly detection and optimization

Forecasting used 36 monthly observations, four candidate methods (last-value naive, three-month mean, annual seasonal, six-month trend), expanding-window backtesting and a final held-out quarter. Each KPI selected its own model. Historical absolute-error scenarios are not formal calibrated prediction intervals.

| KPI | Q1 2026 base scenario | Model |
|---|---:|---|
| Website sessions | 14,436 | Mean-3 |
| New leads | 1,406 | Mean-3 |
| Opportunities | 572 | Mean-3 |
| New customers | 220 | Seasonal |
| Collected cash | USD 2,418,827.54 | Trend-6 |
| End-of-quarter MRR | USD 844,404.24 | Trend-6 |

Against naive, held-out customer and session forecasts were weaker by 59.09% and 4.37% (MAE improvement metric). Do not hide these failures: they motivate baseline review. Collected cash and MRR forecasts were stronger on the held-out quarter, but only three held-out observations are available.

Historical anomaly monitoring used 24 baseline months and 12 monitoring months. Two months were flagged for review and 81 channel-month budget violations were recorded. The alerts are not proof of data corruption or fraud.

The allocation scenario preserved USD 72,337.02 total budget, moving USD 3,555.62 between channels within a 10% adjustment constraint; estimated +47.50 leads and +7.67 customers. These estimates are derived from simulated historical performance and need controlled validation. Management set 1,477 leads as a target against 1,406 forecast; the estimated budget contribution leaves about 23.5 leads of the target gap. MRR is an end-period stock, whereas cash is a quarterly flow. The collected-cash management target (about USD 2,491,392) exceeded the upper scenario (about USD 2,465,633) and warrants feasibility review.

## 8. BI and service design

Power BI semantic model: twelve tables, sixteen relationships and 38 DAX measures in the completed report model; ten-page layout. Some predictive and advanced analytical panels use fixed snapshots. Treat slicer interactions and filtered totals according to their source grain; snapshot panels are not a live retraining facility. The Looker Studio output is a two-page exported snapshot. Streamlit reads CSVs through the shared report repository and provides ten sections including report health.

The local FastAPI API exposes /health, /api/v1/overview, /api/v1/risk, /api/v1/lead-priorities, /api/v1/growth-plan, /api/v1/briefing and POST /api/v1/briefings. It writes uniquely named management JSON files; returns explicit unknown/review states for missing inputs. Bind to localhost. The n8n JSON specifies manual and daily 08:00 Asia/Colombo triggers, health check and briefing creation. Direct API validation was successful; the n8n runtime and schedule are deferred.

## 9. How Gemini works

The adviser first computes factual action records from local validated reports. These facts include aggregate counts and simulated estimates. With rules mode, ordering is determined locally. With Gemini mode, only the action identifiers and aggregate findings are sent to the model. The structured response must be a permutation of all original action IDs, with no duplicates or invented actions. The program preserves finding, reason, recommendation, target, action and measured-result fields; data-quality blockers remain first. Eight valid actions and zero validation notices were observed in the successful live Gemini call.

The model does not calculate financial metrics, execute campaigns, spend funds, or contact leads. Every action is subject to human approval. Measured results are pending until an intervention is performed and audited. This design avoids treating plausible generated language as a source of truth.

## 10. Running the analytical modules

For an already completed project, these commands are a reference, not a mandatory rebuild. Existing SQL views and their upstream dependencies must be present first.

```powershell
python -W error -m src.analytics.exploratory_analysis
python -W error -m src.analytics.customer_journey_analysis
python -W error -m src.attribution.multi_touch_attribution
python -W error -m src.analytics.crm_saas_analysis
python -W error -m src.experimentation.ab_testing
python -W error -m src.features.lead_features
```

Use the actual digital-marketing and lead-model training modules already committed in your repository before the corresponding evaluation stages. Locate them rather than guessing a path:

```powershell
Get-ChildItem src\analytics,src\machine_learning -Filter *.py
```

Then, with the trained model artifacts present:

```powershell
python -W error -m src.machine_learning.lead_model_evaluation
python -W error -m src.machine_learning.lead_prediction
python -W error -m src.forecasting.business_forecasting
python -W error -m src.machine_learning.marketing_anomalies
python -W error -m src.optimization.budget_optimization
python -W error -m src.analytics.quarterly_growth_plan
```

The exact SQL filenames and data source credentials should be verified in the local repository. Preserve the frozen data seed, fixed date range, library versions and model configurations if reproducing the release results. Changes to data or models require a new release baseline rather than weakening validation tolerances.

## 11. Final quality and limitations

671 tests passed at the final reported development checkpoint with warnings treated as errors. The final release validator independently examines fixed local artifacts; it is not meant as an exhaustive audit or a replacement for the already-run analytical tests. If a status is REVIEW, record why and verify manually. If FAIL, investigate before publishing a completion claim.

There is no live CRM, paid advertising integration or production deployment in this portfolio project. No real-world growth claim is supported. Future work: real event interfaces, operational MLOps/drift monitoring, OAuth/role-based access, scheduled n8n validation, secrets management, rollback procedures and controlled incremental-impact measurement.
