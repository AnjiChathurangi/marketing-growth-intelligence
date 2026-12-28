# KPI and Metric Dictionary

**Scope:** IM Cloud Technologies, synthetic B2B SaaS data (2023–2025) and a Q1 2026 simulated plan. GA4 and BigQuery metrics refer to separate public-demo exercises. USD is the simulated reporting currency.

## Measurement rules

1. Calculate aggregate ratios from summed appropriate numerators and denominators rather than averaging per-row percentages.
2. Guard zero or missing denominators. A missing/disallowed ratio is null, not automatically zero.
3. Respect the date, entity grain, cohort eligibility and attribution basis. Do not sum stock metrics (MRR, active customers) across months.
4. Distinguish actual synthetic historical observations, held-out estimates, management targets and hypothetical scenarios.
5. Reconcile totals before interpreting. Credit allocation is not incremental causal impact.
6. A percentage-point change and relative percentage change are different. Record both when comparing rates.

## Acquisition and funnel

| KPI | Definition / calculation | Unit, grain and notes |
|---|---|---|
| Sessions | Count of distinct website session IDs | Sessions; date/channel/device scope |
| Visitors | Distinct visitor IDs | People-like synthetic identifiers; not sessions; deduplicate within reporting period |
| Events | Count of event records at the relevant grain | Events; repeated events possible |
| Leads | Count of generated lead IDs | Leads; creation date for calendar-period KPIs |
| Opportunities | Count of opportunity IDs | Opportunities; opportunity creation date; not guaranteed deals |
| Customers / acquired customers | Count newly acquired customer IDs | Flow by acquisition date, not active customer base |
| Lead conversion | Acquired customers divided by leads × 100 | Use matched lead cohort for propensity; period-total ratio is descriptive if periods differ |
| Session-to-lead rate | Generated leads / sessions × 100 | Percent; distinguish unique converting sessions if several leads per session |
| Stage conversion | Next matched sequential stage count / current stage count × 100 | Percent; use same eligible paths, not independent event totals |
| Stage abandonment | (Current stage − next stage) / current stage × 100 | Percent; terminal stage has no next-step rate |
| Funnel retention from start | Matched stage count / matched starting count × 100 | Percent; same starting cohort |
| Time to stage | Later validated milestone timestamp minus earlier timestamp | Minutes/days; report only matched observations |

## Marketing and attribution

| KPI | Definition / calculation | Unit, grain and notes |
|---|---|---|
| Spend | Sum recorded marketing cost | USD; channel/campaign/period |
| Impressions | Sum recorded ad/display impressions | Count; not unique people |
| CTR | Clicks / impressions × 100 | Percent; same eligible source and period |
| CPC | Spend / clicks | USD per click |
| CPL | Marketing spend / generated leads | USD per lead; exclude unmatched scope |
| Marketing CAC | Recorded marketing spend / acquired customers | USD per new customer; excludes unrecorded sales/other costs |
| ROAS | Ad-attributed revenue / recorded ad spend | Multiple; requires campaign-attributed revenue; not profit |
| Collection multiple | Attributed collected cash / recorded marketing spend | Multiple; descriptive cash efficiency, not campaign ROI |
| Collection share | Channel's attributed collected USD / total collected USD × 100 | Percent; model-specific channel credit |
| Spend share | Channel spend / total spend × 100 | Percent; compare against collection share |
| Allocation gap | Collection share minus spend share | Percentage points; opportunity signal, not causal effect |
| Attribution weight | Allocated credit fraction for eligible touch | Fraction; sums to 1 per attributable customer/model |
| Attribution sensitivity | Difference or range of channel credit across models | USD; use financial reconciliation |
| Revenue efficiency index | Channel revenue per session / overall revenue per session | Ratio; public GA4 practice, not the B2B model |

## Financial and SaaS

| KPI | Definition / calculation | Unit, grain and notes |
|---|---|---|
| Invoiced | Sum monthly_cents / 100 | USD, amount billed; not necessarily collected, not recognized accounting revenue |
| Collected cash | Sum paid_cents / 100 | USD, cash collected during observed period |
| Failed/unpaid amount | Failed billed balances in the simulation | USD; invoiced minus collected in fixed release |
| Collection rate | Collected / invoiced × 100 | Percent |
| Failed invoice rate | Failed invoice records / all invoice records × 100 | Percent; different from unpaid value rate |
| MRR | Sum monthly recurring charges for subscriptions active at period end | USD/month; closing stock |
| ARR | Closing MRR × 12 | USD/year; run-rate approximation, not booked annual revenue |
| ARPA | Closing MRR / closing active customers | USD/account/month |
| New customers | Count customers activated in period | Flow |
| Customer churn | Cancellations / opening active customers × 100 | Percent per month; eligibility/definition must match roll-forward |
| Customer retention | 100% − customer churn under the project's monthly opening-base definition | Percent; different from cumulative cohort retention |
| Revenue churn | Lost recurring revenue of opening cohort / opening MRR × 100 | Percent per month |
| NRR | (Opening MRR − churned MRR − contraction + expansion) / opening MRR × 100 | Percent; exclude new customers; fixed simulation uses relevant opening-base movements |
| Cohort retention | Active customers of an acquired cohort at age / eligible starting cohort size × 100 | Percent; unobserved ages remain missing |
| Weighted cohort retention | Sum retained customers / sum eligible customers × 100 | Percent at same cohort age across observed cohorts |
| Observed collections per customer | Historical cash collected / relevant customer count | USD; affected by customer tenure/censoring |
| Illustrative CLV | ARPA × assumed gross margin fraction / monthly churn fraction | USD, simplified model; positive churn required, assumptions stated |
| CLV:CAC | Illustrative CLV / marketing CAC | Multiple; not full acquisition economics |
| Potential payment recovery | Eligible unpaid balance × assumed recovery fraction | USD scenario; no guarantee, not observed |

## Digital and competitive analytics

| KPI | Definition | Notes |
|---|---|---|
| Delivery rate | Delivered / sent × 100 | Includes all sent messages in denominator |
| Open rate | Opened / delivered × 100 | Unique event flags at the modeled email interaction grain |
| Email CTR | Clicked / delivered × 100 | Not clicks/opened |
| CTOR | Clicked / opened × 100 | Conditional engagement; handle zero opened |
| SEO CTR | Organic search clicks / impressions × 100 | Weighted over relevant keywords/dates |
| Additional click scenario | Eligible impressions × positive estimated CTR gap | Expected clicks; benchmark-based, not guaranteed |
| Social engagement rate | Engagements / impressions × 100 | Weighted across post observations |
| Tracked rival traffic share | Tracked competitor traffic / sum traffic for tracked peer set × 100 | Not industry-wide market share |

## Experimentation and prediction

| KPI | Definition | Notes |
|---|---|---|
| Control/treatment conversion | Converting assignments / eligible assignments × 100 | One row/assignment under experiment definition |
| Absolute uplift | Treatment rate − control rate | Percentage points |
| Relative uplift | (Treatment − control) / control × 100 | Percent; undefined at zero control conversion |
| Two-proportion Z statistic | Observed conversion difference / pooled-null standard error | Test statistic, not impact |
| Holm-adjusted p value | Step-down multiple-testing adjustment of raw p values | Compare with alpha; protects family-wise error |
| Confidence interval | Sampling uncertainty interval for estimated difference | Not guaranteed future effect; distinguish adjusted testing from raw intervals |
| ROC AUC | Area under true-positive vs false-positive rate curve | Discrimination; 0.5 random benchmark |
| Average precision | Weighted summary of precision-recall curve | Sensitive to prevalence; compare against base positive rate |
| Brier score | Mean squared difference between predicted probability and binary label | Lower is better; probability quality |
| Log loss | Mean negative log probability of observed label | Lower is better; penalizes overconfident errors |
| Precision | TP / (TP + FP) | Share of selected positives that convert |
| Recall | TP / (TP + FN) | Share of actual converters identified |
| F1 | 2 × precision × recall / (precision + recall) | Harmonic mean |
| Capacity share | Selected leads / eligible leads | Policy applies to fixed reviewed population |
| Lift at capacity | Precision at capacity / observed positive prevalence | Multiple; 1 equals random expected rate |
| Additional identified vs random | TP − (selected leads × observed prevalence) | Expected comparator, not incremental conversions caused by outreach |
| Mean absolute SHAP | Mean absolute contribution across scored observations | Relative model influence, not causal effect |

## Forecast, risks and management

| KPI | Definition | Notes |
|---|---|---|
| MAE | Mean absolute forecast − actual error | Same target's units |
| RMSE | Square root of mean squared forecast error | Same units; penalizes large errors |
| WAPE | Sum absolute errors / sum absolute actuals × 100 | Percent; undefined at zero denominator |
| Bias | Mean forecast − actual | Positive = overprediction |
| Improvement vs naive | (Naive MAE − model MAE) / naive MAE × 100 | Negative means worse than naive |
| Scenario bounds | Base forecast ± observed absolute-error-derived margins (nonnegative lower when applicable) | Historical scenarios, not calibrated probability intervals |
| Quarterly cash forecast | Sum monthly collected-cash forecasts | USD, flow |
| Quarter-end MRR forecast | MRR forecast for the final month | USD/month, stock |
| Budget violation | Recorded observation in excess of channel budget | Count; investigate variance and source |
| Reallocated budget | Sum positive proposed minus baseline changes | USD; do not double-count donor and recipient changes |
| Estimated lead/customer change | Scenario response under proposed reallocation | Expected count; may be fractional |
| Required improvement | Management target minus forecast baseline | Same units; target not actual outcome |
| Remaining lead gap | Target lead improvement minus estimated allocation contribution | Expected leads remaining; estimates are not causal |
| Review flag | One or more evidence-backed items require human review | Boolean; not autonomous action |

## Fixed release anchors

| Metric | Verified development baseline |
|---|---:|
| Clean records | 1,366,377 |
| Sessions / leads / opportunities / acquired customers | 150,000 / 15,000 / 6,000 / 2,500 |
| Invoiced / collected / failed | USD 16,314,001 / 15,685,501 / 628,500 |
| Dec 2025 closing customers / MRR | 1,755 / USD 786,495 |
| Top-20% test capacity | 416 selected, 120 converters, 367 actual converters |
| Pending lead scores | 615 (123 high priority) |
| Q1 2026 base forecast cash / closing MRR | USD 2,418,827.54 / 844,404.24 |
| Fixed allocation budget / moved | USD 72,337.02 / 3,555.62 |
| Historical alerts / violations | 2 / 81 |

These anchors are for regression-checking this release. Updated simulations should use newly validated baselines.
