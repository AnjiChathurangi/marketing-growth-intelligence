"""Read-only release checks for the completed IM Cloud synthetic portfolio.

Run from the repository root:
    python -m src.validation.final_project_validation --run-tests

This validator reads local artifacts and optionally runs pytest. It does not
reload PostgreSQL, change data, contact Gemini, execute n8n, or publish files.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import subprocess
import sys
from uuid import uuid4
from zipfile import ZipFile, BadZipFile

import pandas as pd
import pyarrow.parquet as pq

from application.services.report_service import ReportRepository, prepare_history, summarize_history

ROOT = Path(__file__).resolve().parents[2]
TABLE_ROWS = {
    "marketing_channels": 10, "services": 8, "sales_representatives": 25,
    "companies": 5000, "campaigns": 150, "marketing_budgets": 360,
    "campaign_daily_performance": 41803, "visitors": 80000,
    "website_sessions": 150000, "website_events": 551022, "leads": 15000,
    "opportunities": 6000, "customers": 2500, "subscriptions": 2500,
    "payments": 35849, "marketing_touchpoints": 200000, "email_campaigns": 100,
    "email_interactions": 100000, "seo_keywords": 500, "seo_daily_performance": 109600,
    "social_media_posts": 4980, "competitors": 10, "competitor_metrics": 10950,
    "experiments": 10, "experiment_assignments": 50000,
}
EXPECTED_HISTORY = {
    "sessions": 150000, "new_leads": 15000, "opportunities": 6000,
    "new_customers": 2500, "collected_usd": 15685501, "closing_mrr": 786495,
}
ACTION_IDS = {
    "budget_control", "payment_recovery", "attribution_review", "forecast_review",
    "lead_priority", "experiment_rollout", "budget_allocation", "risk_months",
}
MEASURED_PENDING = "Not measured. Requires an approved intervention and follow-up measurement."


class ReviewRequired(Exception):
    """A check is incomplete or needs human confirmation."""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def near(actual, expected, tolerance=.01):
    try:
        actual = float(actual)
        return math.isfinite(actual) and math.isclose(actual, expected, abs_tol=tolerance, rel_tol=0)
    except (ValueError, TypeError, OverflowError):
        return False


def numeric(frame, column):
    values = pd.to_numeric(frame[column], errors="raise")
    require(not values.isna().any() and not values.isin([float("inf"), -float("inf")]).any(),
            f"Non-finite value in {column}.")
    return values


def checked(name, fn):
    try:
        detail = fn()
        status = "PASS"
    except ReviewRequired as exc:
        status, detail = "REVIEW", str(exc)
    except Exception as exc:
        # Individual failures are collected so the rest of the release checks
        # can run. No exception messages with possible credentials are exported
        # for unnamed errors.
        status = "FAIL"
        detail = str(exc) if isinstance(exc, (ValueError, FileNotFoundError, KeyError)) else type(exc).__name__
    return {"check": name, "status": status, "detail": detail}


def clean_inventory(root):
    folder = root / "data" / "processed" / "clean_v1"
    actual = {p.stem: pq.ParquetFile(p).metadata.num_rows for p in folder.glob("*.parquet")}
    require(actual == TABLE_ROWS,
            f"Clean inventory differs. Missing={sorted(set(TABLE_ROWS)-set(actual))}; "
            f"extra={sorted(set(actual)-set(TABLE_ROWS))}; count mismatches="
            f"{[k for k in TABLE_ROWS if k in actual and actual[k] != TABLE_ROWS[k]]}")
    return f"{len(actual)} tables, {sum(actual.values()):,} records; Parquet row metadata verified."


def quality_audit(root):
    folder = root / "data" / "processed" / "validation" / "simulation_v1"
    quality = pd.read_csv(folder / "quality_report.csv")
    require(len(quality) == len(TABLE_ROWS) and quality["table"].is_unique, "Quality audit table count/key mismatch.")
    totals = {"raw": 1366432, "duplicates": 25, "corrected": 60,
              "quarantined": 30, "cleaned": 1366377}
    for col, expected in totals.items():
        require(near(numeric(quality, col).sum(), expected, 0), f"Audit total mismatch: {col}")
    require(quality.raw.eq(quality.cleaned + quality.duplicates + quality.quarantined).all(),
            "Record reconciliation failed.")
    checks = pd.read_csv(folder / "clean_checks.csv")
    require(len(checks) == 59 and numeric(checks, "violations").eq(0).all(), "Clean integrity audit failed.")
    return "59 clean integrity checks; 25 duplicates removed, 60 corrections, 30 quarantined."


def payment_control(root):
    path = root / "data" / "processed" / "clean_v1" / "payments.parquet"
    payments = pd.read_parquet(path, columns=["monthly_cents", "paid_cents", "failed"])
    invoiced = numeric(payments, "monthly_cents")
    paid = numeric(payments, "paid_cents")
    require(payments.failed.isin([True, False]).all() and not payments.failed.isna().any(), "Invalid failed flag.")
    failed = payments.failed.astype(bool)
    require(int(invoiced.sum()) == 1631400100 and int(paid.sum()) == 1568550100,
            "Invoice or collection total differs from release.")
    require(int(invoiced[failed].sum()) == 62850000, "Failed invoice amount differs.")
    require(paid.eq(invoiced.where(~failed, 0)).all(), "Payment-level amount inconsistency.")
    return "USD 16,314,001 invoiced; USD 15,685,501 collected; USD 628,500 failed."


def database_audit(root):
    path = root / "data" / "processed" / "validation" / "simulation_v1" / "postgres_load.csv"
    if not path.is_file():
        raise ReviewRequired("PostgreSQL deployment log not found at the expected path; retain the successful deployment evidence.")
    frame = pd.read_csv(path)
    key = next((k for k in ("table_name", "table") if k in frame.columns), None)
    count = next((k for k in ("rows", "row_count", "records") if k in frame.columns), None)
    require(key is not None and count is not None and frame[key].is_unique, "Unknown deployment log fields.")
    actual = dict(zip(frame[key].astype(str), numeric(frame, count)))
    require(actual == TABLE_ROWS, "PostgreSQL recorded row counts do not match clean files.")
    return "Prior PostgreSQL load audit matches all 25 tables (no live database query)."


def history_control(repo):
    history = prepare_history(repo.load("history"))
    require(len(history) == 36 and history.month.iloc[0].strftime("%Y-%m") == "2023-01"
            and history.month.iloc[-1].strftime("%Y-%m") == "2025-12", "Unexpected history range.")
    require(history.month.dt.to_period("M").astype(str).tolist() ==
            pd.period_range("2023-01", "2025-12", freq="M").astype(str).tolist(), "Missing calendar month.")
    summary = summarize_history(history)
    for key, value in EXPECTED_HISTORY.items():
        require(near(summary[key], value), f"Historical metric mismatch: {key}")
    return "36 consecutive months; sessions, leads, opportunities, customers, collections and MRR reconciled."


def attribution_control(repo):
    frame = repo.load("attribution")
    require(len(frame) == 10 and frame.channel.is_unique, "Expected ten unique channels.")
    for column in ("first_touch", "last_touch", "linear", "time_decay", "position_based"):
        require(near(numeric(frame, column).sum(), 15685501, .10),
                f"Attribution model does not reconcile: {column}.")
    # Allow at most a few cents for per-channel CSV rounding.
    return "All five attribution models reconcile to historical collections within USD 0.10."


def crm_control(repo):
    frame = repo.load("saas").copy()
    frame["date_key"] = pd.to_datetime(frame.month, errors="raise")
    last = frame.sort_values("date_key").iloc[-1]
    require(last.date_key.strftime("%Y-%m") == "2025-12", "Unexpected closing month.")
    require(near(last.closing_customers, 1755, 0) and near(last.closing_mrr_usd, 786495),
            "Closing customer or MRR mismatch.")
    return "December 2025: 1,755 active customers and USD 786,495 MRR."


def experiment_control(repo):
    frame = repo.load("experiments")
    require(len(frame) == 10 and frame.experiment_name.is_unique, "Expected ten unique experiments.")
    candidates = frame.loc[frame.recommendation.astype(str).str.strip().str.casefold().eq("rollout candidate")]
    require(set(candidates.experiment_name.astype(str)) == {"Form length", "FAQ", "Hero copy"},
            "Rollout candidate set differs from the validated release.")
    require(numeric(candidates, "absolute_uplift_pp").gt(0).all(), "Non-positive candidate uplift.")
    if "adjusted_significant" in frame:
        count = frame.adjusted_significant.astype(str).str.casefold().isin({"true", "1", "1.0"}).sum()
        require(count == 3, "Unexpected Holm-adjusted significance count.")
    return "Ten experiments and three validated rollout candidates."


def lead_control(repo):
    frame = repo.load("predictions")
    require(len(frame) == 615 and frame.lead_id.is_unique and not frame.lead_id.isna().any(),
            "Expected 615 unique pending lead IDs.")
    counts = frame.priority.astype(str).str.strip().str.casefold().value_counts().to_dict()
    require(counts == {"high": 123, "medium": 184, "low": 308}, "Lead-priority counts differ.")
    return "615 pending leads, including 123 high-priority leads."


def forecast_control(repo):
    frame = repo.load("quarter")
    require(len(frame) == 6 and frame.metric.is_unique, "Expected six unique quarterly targets.")
    actual = dict(zip(frame.metric, numeric(frame, "base_forecast")))
    expected = {"Website Sessions": 14436, "New Leads": 1406, "Sales Opportunities": 572,
                "New Customers": 220, "Collected Revenue": 2418827.54,
                "Monthly Recurring Revenue": 844404.24}
    for key, value in expected.items():
        require(near(actual.get(key), value, .02), f"Forecast mismatch: {key}")
    lower, upper = numeric(frame, "lower_scenario"), numeric(frame, "upper_scenario")
    require((lower <= frame.base_forecast).all() and (upper >= frame.base_forecast).all(),
            "Malformed scenario bounds.")
    return "Six Q1 2026 forecasts and their lower/base/upper scenarios validated."


def budget_control(repo):
    frame = repo.load("budget")
    require(len(frame) == 10 and frame.channel.is_unique, "Expected ten unique budget channels.")
    baseline, proposed = numeric(frame, "baseline_usd"), numeric(frame, "proposed_usd")
    require(baseline.ge(0).all() and proposed.ge(0).all(), "Negative budget.")
    require(near(baseline.sum(), 72337.02, .05) and near(proposed.sum(), baseline.sum(), .05),
            "Budget reconciliation failed.")
    moved = (proposed - baseline).clip(lower=0).sum()
    require(near(moved, 3555.62, .05), "Reallocation amount differs from validated release.")
    return "USD 72,337.02 baseline and proposed; USD 3,555.62 reallocated (scenario)."


def latest_json(folder, pattern):
    paths = sorted(folder.glob(pattern), key=lambda p: p.stat().st_mtime_ns, reverse=True)
    if not paths:
        raise FileNotFoundError(f"No saved {pattern} under {folder}.")
    return paths


def briefing_control(root):
    first = latest_json(root / "reports" / "management" / "automated", "briefing_*.json")[0]
    data = json.loads(first.read_text(encoding="utf-8-sig"))
    require(data["requires_review"] is True, "Expected a management review flag.")
    require(data["risk"]["monthly_alerts"] == 2, "Historical alert count mismatch.")
    require(data["risk"]["budget_violation_count"] == 81, "Budget violation count mismatch.")
    require(data["lead_priorities"]["high_priority"] == 123, "Briefing lead count mismatch.")
    return f"{first.name}: 2 alerts, 81 violations, 123 priority leads."


def advisor_control(root):
    folder = root / "reports" / "management" / "ai_recommendations"
    paths = latest_json(folder, "growth_advice_*.json")
    for path in paths:
        report = json.loads(path.read_text(encoding="utf-8-sig"))
        if report.get("provider") != "gemini":
            continue
        actions = report["actions"]
        require(len(actions) == 8 and {a["action_id"] for a in actions} == ACTION_IDS,
                "Gemini report action set differs.")
        require([a["priority"] for a in actions] == list(range(1, 9)), "Invalid rank sequence.")
        require(report.get("requires_review") is True and not report.get("validation_notices"),
                "Expected human review and no validation notices.")
        require(bool(report.get("gemini_model")) and report.get("external_ai_requested") is True,
                "Missing Gemini metadata.")
        require(all(a["measured_result"] == MEASURED_PENDING for a in actions),
                "An unmeasured intervention was presented as a measured result.")
        md = path.with_suffix(".md")
        require(md.is_file() and md.stat().st_size > 0, "Matching Markdown report missing.")
        return f"{path.name}: eight unique ranked actions; matching Markdown present. Saved output only."
    raise ReviewRequired("No saved Gemini report found; offline output may exist. Rerun the adviser with --provider gemini.")


def powerbi_control(root):
    folder = root / "dashboards" / "power_bi"
    paths = sorted(folder.glob("*.pbix"))
    require(bool(paths), "No Power BI report found directly in dashboards/power_bi.")
    for path in paths:
        try:
            with ZipFile(path) as package:
                names = package.namelist()
                if "Report/Layout" in names:
                    raw = package.read("Report/Layout")
                    encoding = "utf-16-le" if b"\x00" in raw[:32] else "utf-8-sig"
                    layout = json.loads(raw.decode(encoding).lstrip("\ufeff"))
                    pages = len(layout.get("sections", []))
                    if pages == 10 and "DataModel" in names:
                        return f"{path.name}: ten-page layout and embedded DataModel present."
        except (BadZipFile, UnicodeError, ValueError):
            continue
    raise ReviewRequired("PBIX file exists but ten-page legacy layout was not confirmed. Open report in Power BI Desktop to verify.")


def looker_control(root):
    folder = root / "dashboards" / "looker_studio"
    names = []
    for path in sorted(folder.rglob("*.pdf")):
        with path.open("rb") as handle:
            if handle.read(5) == b"%PDF-":
                names.append(path.name)
    require(bool(names), "Looker Studio PDF not found under dashboards/looker_studio.")
    return "PDF export header present: " + ", ".join(names) + ". Check visual pages in PDF viewer."


def workflow_control(root):
    path = root / "workflows" / "n8n" / "daily_management_briefing.json"
    config = json.loads(path.read_text(encoding="utf-8-sig"))
    types = {node["type"] for node in config["nodes"]}
    require({"n8n-nodes-base.manualTrigger", "n8n-nodes-base.scheduleTrigger",
             "n8n-nodes-base.httpRequest"}.issubset(types), "Workflow is missing expected node types.")
    return "n8n JSON contains manual, scheduled and HTTP nodes. Runtime scheduling not verified."


def git_control(root):
    proc = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=False)
    if proc.returncode != 0:
        raise ReviewRequired("Git inventory unavailable.")
    paths = proc.stdout.decode("utf-8", errors="replace").split("\0")
    risky = []
    for item in paths:
        if not item:
            continue
        p = Path(item)
        parts = {part.casefold() for part in p.parts}
        name = p.name.casefold()
        if (parts & {".venv", "node_modules", ".n8n"} or
                (name.startswith(".env") and name != ".env.example") or
                name in {"secrets.toml", "credentials.json", "service_account.json"} or
                name.endswith((".pem", ".key", ".p12"))):
            risky.append(item)
    require(not risky, f"Potential secret/runtime paths tracked: {risky}")
    return "No common credential or runtime filenames in the Git index. Not a content-level secret audit."


def test_control(root):
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-W", "error"], cwd=root,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    output = proc.stdout + "\n" + proc.stderr
    print(output.strip())
    require(proc.returncode == 0, f"pytest exited with {proc.returncode}.")
    matches = re.findall(r"(\d+) passed", output)
    require(bool(matches) and int(matches[-1]) >= 671, "Expected at least the 671-test release baseline.")
    return f"{matches[-1]} tests passed with warnings treated as errors."


def validate(root, run_tests=False):
    root = Path(root).resolve()
    repo = ReportRepository(root)
    checks = [
        ("Clean Parquet inventory", lambda: clean_inventory(root)),
        ("Data-quality audit", lambda: quality_audit(root)),
        ("Payment reconciliation", lambda: payment_control(root)),
        ("PostgreSQL deployment audit", lambda: database_audit(root)),
        ("Historical KPIs", lambda: history_control(repo)),
        ("Attribution reconciliation", lambda: attribution_control(repo)),
        ("SaaS closing metrics", lambda: crm_control(repo)),
        ("Experiment recommendations", lambda: experiment_control(repo)),
        ("Pending lead priorities", lambda: lead_control(repo)),
        ("Quarterly forecast", lambda: forecast_control(repo)),
        ("Budget reconciliation", lambda: budget_control(repo)),
        ("Saved API briefing", lambda: briefing_control(root)),
        ("Saved Gemini recommendation report", lambda: advisor_control(root)),
        ("Power BI deliverable", lambda: powerbi_control(root)),
        ("Looker Studio export", lambda: looker_control(root)),
        ("Streamlit and API source", lambda: source_control(root)),
        ("n8n workflow definition", lambda: workflow_control(root)),
        ("Git filename safety", lambda: git_control(root)),
        ("Test suite", lambda: test_control(root) if run_tests else "Skipped; rerun with --run-tests to record current test results."),
    ]
    rows = []
    for name, fn in checks:
        if name == "Test suite" and not run_tests:
            result = {"check": name, "status": "REVIEW", "detail": "Not executed; use --run-tests."}
        else:
            result = checked(name, fn)
        rows.append(result)
        print(f"{result['status']:6} | {name} | {result['detail']}", flush=True)
    counts = {s: sum(r["status"] == s for r in rows) for s in ("PASS", "REVIEW", "FAIL")}
    status = "FAIL" if counts["FAIL"] else "PASS_WITH_REVIEW" if counts["REVIEW"] else "PASS"
    return {
        "organization": "IM Cloud Technologies", "scope": "Fixed synthetic portfolio release 2023–2025",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "release_status": status, "counts": counts, "checks": rows,
        "deferred": ["n8n runtime and scheduled execution validation",
                     "Production deployment, live marketing campaigns and realized business impact"],
    }


def source_control(root):
    required = ["application/app.py", "application/services/report_service.py",
                "src/automation/reporting_api.py", "src/ai/growth_advisor.py"]
    missing = [name for name in required if not (root / name).is_file()]
    require(not missing, f"Missing application source: {missing}")
    return "Streamlit dashboard, report service, reporting API and growth adviser source present."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--run-tests", action="store_true")
    args = parser.parse_args()
    result = validate(args.root, args.run_tests)
    directory = args.root.resolve() / "reports" / "management" / "final_validation"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"release_validation_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}_{uuid4().hex[:8]}.json"
    with path.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, ensure_ascii=False, allow_nan=False)
    print("\nFINAL RELEASE STATUS:", result["release_status"], result["counts"])
    print("Saved:", path)
    print("Deferred: actual n8n scheduled execution; no production impact claims.")
    return 1 if result["release_status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
