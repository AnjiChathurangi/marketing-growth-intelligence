"""Interactive marketing analytics dashboard using the project report exports."""
from pathlib import Path
import sys
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from application.services.report_service import (REPORTS, ReportRepository, read_csv,
                                                 prepare_history, summarize_history)

st.set_page_config(page_title="IM Cloud | Growth Intelligence", page_icon="📈", layout="wide")
repo = ReportRepository(ROOT)
BLUE = "#2563EB"
TEAL = "#0D9488"
PALETTE = [BLUE, TEAL, "#D97706", "#7C3AED", "#64748B", "#DC2626"]

# Only layout spacing is overridden. Native light and dark themes still work.
st.markdown("""<style>
.block-container {padding-top: 2rem; padding-bottom: 2rem; max-width: 1450px;}
[data-testid="stMetric"] {border:1px solid rgba(128,128,128,.25);border-radius:12px;padding:15px;}
</style>""", unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def cached_read(path: str, last_modified: int, required: tuple[str, ...]):
    return read_csv(Path(path), required)

def load(key, optional=False):
    try:
        path = repo.locate(key)
        return cached_read(str(path), path.stat().st_mtime_ns, REPORTS[key].required)
    except (FileNotFoundError, ValueError, pd.errors.ParserError) as exc:
        st.warning(str(exc))
        return None

def money(value):
    return "—" if value is None or pd.isna(value) else f"${value:,.0f}"

def pct(value):
    return "—" if value is None or pd.isna(value) else f"{value:.2%}"

def cards(items):
    for slot, (label, value) in zip(st.columns(len(items)), items):
        slot.metric(label, value)

def table(frame, title, key=None):
    if frame is None:
        return
    st.markdown(f"**{title}**")
    st.dataframe(frame, hide_index=True, width="stretch")
    if key:
        st.download_button("Export CSV", frame.to_csv(index=False).encode(), f"{key}.csv",
                           "text/csv", key=f"download_{key}")

def draw(fig):
    fig.update_layout(height=340, margin=dict(l=10,r=10,t=25,b=10),
                      legend_title_text="", legend=dict(orientation="h",y=-.22),
                      hoverlabel=dict(namelength=-1))
    st.plotly_chart(fig, width="stretch", config={"displaylogo":False})

def bar(frame, category, metrics, title, horizontal=True, limit=None):
    if frame is None:
        return
    metrics = [c for c in metrics if c in frame]
    if category not in frame or not metrics:
        st.info(f"Chart requires {category} and at least one requested metric.")
        return
    values = frame[[category]+metrics].copy()
    for m in metrics:
        values[m] = pd.to_numeric(values[m], errors="coerce")
    values = values.sort_values(metrics[0],ascending=False)
    if limit:
        values = values.head(limit)
    if horizontal:
        values = values.iloc[::-1]
        fig = px.bar(values, x=metrics, y=category, orientation="h",
                     barmode="group", color_discrete_sequence=PALETTE)
    else:
        fig = px.bar(values, x=category, y=metrics, barmode="group",
                     color_discrete_sequence=PALETTE)
    st.markdown(f"**{title}**")
    draw(fig)

def line(frame, category, metrics, title):
    if frame is None:
        return
    metrics = [c for c in metrics if c in frame]
    if category not in frame or not metrics:
        st.info("Required chart columns are unavailable.")
        return
    data = frame[[category]+metrics].copy()
    if category in ("month","forecast_month","activity_date"):
        data[category] = pd.to_datetime(data[category], errors="coerce")
    for m in metrics:
        data[m] = pd.to_numeric(data[m],errors="coerce")
    st.markdown(f"**{title}**")
    draw(px.line(data.sort_values(category), x=category, y=metrics, markers=True,
                 color_discrete_sequence=PALETTE))

def header(title, subtitle):
    st.title(title)
    st.caption(subtitle)

def executive():
    header("Executive overview","Historical simulation • Filter calendar-period metrics by year")
    source = load("history")
    if source is None:
        return
    try:
        history = prepare_history(source)
    except ValueError as exc:
        st.error(str(exc))
        return
    years = sorted(history.month.dt.year.unique().tolist())
    selected = st.multiselect("Reporting years", years, default=years)
    view = history[history.month.dt.year.isin(selected)]
    if view.empty:
        st.info("Select at least one reporting year.")
        return
    metrics = summarize_history(view)
    cards([("Collected revenue",money(metrics["collected_usd"])),
           ("Sessions",f'{metrics["sessions"]:,.0f}'),
           ("New leads",f'{metrics["new_leads"]:,.0f}'),
           ("New customers",f'{metrics["new_customers"]:,.0f}'),
           ("Closing MRR",money(metrics["closing_mrr"]))])
    st.caption(f'MRR as of {metrics["closing_month"]}. Collections are cumulative across selected months.')
    a,b=st.columns(2)
    with a: line(view,"month",["collected_usd"],"Monthly collections • USD")
    with b: line(view,"month",["mrr_usd"],"Closing MRR • USD")
    a,b=st.columns(2)
    with a: line(view,"month",["new_leads","opportunities","new_customers"],"Acquisition trends")
    with b: line(view,"month",["sessions"],"Website sessions")
    cards([("Period sessions to leads",pct(metrics["session_to_lead"])),
           ("Period leads to customers",pct(metrics["period_lead_to_customer"]))])
    st.caption("Period ratios compare aggregate counts. Use the customer-journey reports for cohort-based conversion.")
    table(view,"Filtered history", "history")

def acquisition():
    header("Marketing & attribution","Full-history channel summaries • No period filter for lifetime allocations")
    data=load("channels")
    a,b=st.columns(2)
    with a: bar(data,"channel",["spend_share_pct","collection_share_pct"],"Spend and collection shares (%)")
    with b: bar(data,"channel",["allocation_gap_pp"],"Allocation gap (percentage points)")
    table(data,"Channel efficiency","channels")
    st.subheader("Multi-touch attribution")
    attribution=load("attribution")
    if attribution is not None:
        models=[c for c in ["first_touch","last_touch","linear","time_decay","position_based"] if c in attribution]
        selected=st.selectbox("Attribution model",models)
        bar(attribution,"channel",[selected],"Attributed historical collections • USD")
        cards([(selected.replace("_"," ").title(),money(pd.to_numeric(attribution[selected]).sum()))])
        st.caption("Each model distributes the same total collections. Never add different attribution models together.")
        table(attribution,"Attribution comparison","attribution")

def journey():
    header("Customer journey & CRM","Full-history acquisition cohorts and recurring revenue")
    data=load("journey",optional=True)
    if data is not None and {"stage","stage_count"} <= set(data):
        draw(px.funnel(data,x="stage_count",y="stage",color_discrete_sequence=[TEAL]))
        table(data,"Sequential journey metrics","journey")
    else:
        st.info("Sequential funnel report is unavailable or has a different schema. Calendar-period totals remain available in Executive overview.")
    a,b=st.columns(2)
    with a:
        device=load("devices")
        bar(device,"device",["conversion_pct","lead_to_customer_pct"],"Lead conversion by device (%)")
        table(device,"Device details")
    with b:
        economics=load("economics")
        bar(economics,"channel",["marketing_cac_usd"],"Marketing CAC by channel • USD")
    saas=load("saas")
    if saas is not None and not saas.empty:
        data=saas.sort_values("month")
        latest=data.iloc[-1]
        cards([("Closing customers",f'{latest["closing_customers"]:,.0f}'),
               ("Closing MRR",money(latest["closing_mrr_usd"])),
               ("Closing ARR",money(latest.get("arr_usd")))])
        a,b=st.columns(2)
        with a: line(data,"month",["closing_mrr_usd"],"Closing monthly revenue")
        with b: line(data,"month",["new_customers","cancelled_customers"],"Customer movement")
    cohort=load("cohort")
    line(cohort,"cohort_age",["weighted_retention_pct"],"Weighted cohort retention (%)")
    table(cohort,"Eligible and retained customers by cohort age")
    table(load("payments"),"Illustrative payment recovery scenarios")

def digital():
    header("Digital marketing","Email, SEO, social media and competitor tracking • Simulation")
    a,b=st.columns(2)
    with a:
        table(load("email"),"Email campaign summary")
    with b:
        bar(load("social"),"platform",["engagement_rate_pct"],"Social engagement (%)")
    seo=load("seo")
    if seo is not None:
        bar(seo,"keyword",["potential_additional_clicks"],"SEO opportunities • estimated additional clicks",limit=10)
        table(seo,"Search keyword intelligence","seo")
    competitors=load("competitors")
    if competitors is not None:
        bar(competitors,"competitor",["tracked_traffic_share_pct"],"Tracked competitor traffic share (%)")
        table(competitors,"Competition benchmark")

def experiments():
    header("Growth experiments","Statistical evidence, effect sizes and sample-size planning")
    data=load("experiments")
    if data is not None:
        if "recommendation" in data:
            options=["All"]+sorted(data.recommendation.dropna().astype(str).unique().tolist())
            recommendation=st.selectbox("Decision",options)
            if recommendation!="All":
                data=data[data.recommendation==recommendation]
        bar(data,"experiment_name",["absolute_uplift_pp"],"Absolute conversion uplift (percentage points)")
        table(data,"Statistical test results and adjusted significance","experiments")
        st.caption("Review multiple-testing-adjusted significance and uncertainty before rollout.")
    table(load("sample_size"),"Sample size planning")

def scoring():
    header("Predictive lead scoring","Exported predictions from the frozen model • No retraining in the dashboard")
    evaluation=load("evaluation")
    if evaluation is not None:
        test=evaluation[evaluation.partition.astype(str).str.casefold()=="test"]
        if not test.empty:
            row=test.iloc[0]
            metrics=[("Test ROC AUC",f'{float(row["roc_auc"]):.3f}'),
                     ("Average precision",f'{float(row["average_precision"]):.3f}')]
            if "brier_score" in row:
                metrics.append(("Brier score",f'{float(row["brier_score"]):.3f}'))
            cards(metrics)
        table(evaluation,"Frozen model evaluation")
    capacity=load("capacity")
    if capacity is not None:
        line(capacity,"capacity_pct",["lift"],"Historical test lift by sales capacity")
        table(capacity,"Historical capacity policy performance")
    importance=load("importance")
    if importance is not None:
        if "importance_share_pct" in importance:
            bar(importance,"feature",["importance_share_pct"],"Grouped importance share (%)",limit=10)
        else:
            bar(importance,"feature",["mean_absolute_shap"],"Mean absolute SHAP contribution",limit=10)
    predictions=load("predictions")
    if predictions is not None:
        cards([("Pending leads",f"{len(predictions):,}"),
               ("High priority",f"{predictions.priority.astype(str).str.casefold().eq('high').sum():,}")])
        choices=sorted(predictions.priority.dropna().astype(str).unique().tolist())
        selected=st.multiselect("Priority",choices,default=choices)
        view=predictions[predictions.priority.astype(str).isin(selected)]
        visible=[c for c in ["lead_id","channel","device","lead_score","priority"] if c in view]
        if "lead_score" in view:
            view=view.sort_values("lead_score",ascending=False)
        table(view[visible],"Pending sales queue","prioritized_leads")
    st.caption("Model lift comes from held-out historical data. SHAP explanations describe model behavior, and the pending cohort has no observed future outcomes.")

def forecasting():
    header("Forecasting & growth planning","Historical training period 2023–2025 • Q1 2026 simulated forecast")
    data=load("forecast")
    if data is not None and not data.empty:
        targets=data.target.dropna().astype(str).unique().tolist()
        if targets:
            metric=st.selectbox("Forecast target",targets,format_func=lambda x:x.replace("_"," ").title())
            view=data[data.target.astype(str)==metric]
            date=next((c for c in ["forecast_month","month","date"] if c in view),None)
            if date: line(view,date,["lower_scenario","base_forecast","upper_scenario"],"Historical-error scenarios")
            table(view,"Selected forecast","forecast")
    table(load("quarter"),"Quarterly forecast summary")
    table(load("holdout"),"Held-out forecast accuracy")
    table(load("targets"),"Management KPI targets")
    table(load("roadmap"),"Quarterly experiment roadmap")

def risk():
    header("Optimization & risk","Fixed-budget scenarios and historical alert review")
    data=load("budget")
    if data is not None:
        if {"baseline_usd","proposed_usd"}<=set(data):
            cards([("Baseline budget",money(data.baseline_usd.sum())),
                   ("Proposed budget",money(data.proposed_usd.sum()))])
            bar(data,"channel",["baseline_usd","proposed_usd"],"Baseline vs proposed marketing budget")
        bar(data,"channel",["change_usd"],"Proposed reallocation by channel")
        table(data,"Recommended allocation","budget")
    table(load("anomalies"),"Historical monthly risk review")
    table(load("violations"),"Budget violations")
    table(load("initiatives"),"Management recommendations")
    st.caption("Budget gains are estimates under historical efficiency assumptions. Experimental validation is required.")

def ga4():
    header("GA4 demo acquisition","Google Merchandise Store • Independent dataset")
    data=load("ga4")
    if data is not None:
        a,b=st.columns(2)
        with a: bar(data,"channel",["sessions"],"Sessions by channel")
        with b: bar(data,"channel",["revenue_per_session"],"Revenue per session")
        table(data,"GA4 channel analytics","ga4")
    table(load("ga4_reconciliation"),"Traffic reconciliation")
    st.caption("GA4 demo data is separate from the IM Cloud simulated CRM dataset. Do not join their totals.")

def status():
    header("Report health","Source files, validation status and row counts")
    with st.spinner("Checking analytical reports..."):
        inventory=repo.inventory()
    cards([("Ready exports",str((inventory.status=="READY").sum())),
           ("Require review",str((inventory.status=="REVIEW").sum()))])
    table(inventory,"Report inventory","report_health")
    st.caption("A REVIEW status means the named CSV is absent, ambiguous or fails its required-column check. The application displays the specific filename to investigate.")

pages = {
    "Executive overview": executive,
    "Marketing & attribution": acquisition,
    "Customer journey & CRM": journey,
    "Digital marketing": digital,
    "Growth experiments": experiments,
    "Predictive lead scoring": scoring,
    "Forecasting & growth": forecasting,
    "Optimization & risk": risk,
    "GA4 demo acquisition": ga4,
    "Report health": status,
}
with st.sidebar:
    st.markdown("## IM CLOUD")
    st.caption("Marketing Growth Intelligence")
    choice=st.radio("Navigation",list(pages),label_visibility="collapsed")
    st.divider()
    st.caption("Simulated business data and separate public GA4 analysis")
    if st.button("Refresh report cache",width="stretch"):
        st.cache_data.clear()
        st.rerun()

pages[choice]()
