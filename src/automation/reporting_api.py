"""Local reporting API backed by the existing marketing analytics CSV exports.

Run from the project root:
    python -m uvicorn src.automation.reporting_api:app --host 127.0.0.1 --port 8000
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated
from uuid import uuid4
import json
import math

import pandas as pd
from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from application.services.report_service import (
    ReportRepository, prepare_history, summarize_history,
)

ROOT = Path(__file__).resolve().parents[2]
READ_ERRORS = (FileNotFoundError, ValueError, OSError, pd.errors.ParserError, UnicodeError)


def _optional(repo: ReportRepository, key: str):
    """Do not fabricate metrics when an analytical export is unavailable."""
    try:
        data = repo.load(key)
        return data, None
    except READ_ERRORS as exc:
        return None, str(exc)


def _number_sum(frame: pd.DataFrame, name: str) -> float | None:
    if frame.empty or name not in frame:
        return None
    values = pd.to_numeric(frame[name], errors="coerce")
    if values.isna().any() or values.isin([float("inf"), -float("inf")]).any():
        return None
    return round(float(values.sum()), 6)


def _records(frame: pd.DataFrame, fields: list[str], limit: int = 100) -> list[dict]:
    """Return JSON-compatible scalar values, with null for missing cells."""
    columns = [c for c in fields if c in frame]
    if not columns:
        return []
    return json.loads(frame[columns].head(limit).to_json(orient="records", date_format="iso"))


def _alert_mask(frame: pd.DataFrame) -> pd.Series | None:
    # A monitoring export can include non-alert months. Count only an
    # explicit review flag or severity, never every monitoring record.
    truth = {"true", "1", "yes", "y", "review", "alert", "flagged"}
    false = {"false", "0", "no", "n", "normal", "pass", "ok", "monitor", ""}
    for field in ("review", "review_required", "requires_review", "risk_alert",
                  "is_alert", "is_flagged", "is_anomaly", "alert_flag"):
        if field in frame:
            values = frame[field].astype(str).str.strip().str.casefold()
            if values.isin(truth | false).all():
                return values.isin(truth)
    if "severity" in frame:
        values = frame.severity.astype(str).str.strip().str.casefold()
        alert_levels = {"critical", "high", "medium", "alert", "review"}
        normal_levels = {"low", "normal", "none", "monitor", "no alert", ""}
        if values.isin(alert_levels | normal_levels).all():
            return values.isin(alert_levels)
    # The absence of a recognised classification is not a zero-alert result.
    return None


def load_overview(repo: ReportRepository, year: int | None = None) -> dict:
    try:
        history = prepare_history(repo.load("history"))
        if year is not None:
            history = history.loc[history.month.dt.year.eq(year)]
            if history.empty:
                raise HTTPException(404, detail=f"No historical observations for {year}.")
        metrics = summarize_history(history)
    except READ_ERRORS as exc:
        raise HTTPException(503, detail=f"Historical report unavailable: {exc}") from exc
    return {
        "scope": "IM Cloud simulated calendar-period history",
        "period_start": history.month.min().strftime("%Y-%m-%d"),
        "period_end_month": history.month.max().strftime("%Y-%m-%d"),
        "months": len(history),
        "metrics": metrics,
    }


def load_risk(repo: ReportRepository) -> dict:
    monthly, monthly_error = _optional(repo, "anomalies")
    violations, violation_error = _optional(repo, "violations")
    alerts_count = None
    alerts = []
    if monthly is not None:
        mask = _alert_mask(monthly)
        if mask is not None:
            flagged = monthly.loc[mask]
            alerts_count = int(flagged.month.nunique()) if "month" in flagged else int(len(flagged))
            alerts = _records(flagged, ["month", "severity", "risk_score", "flagged_metrics", "flags"], 100)
        else:
            monthly_error = "The anomaly report has no recognised alert classification."
    return {
        "scope": "Historical monitoring exports; not live incident detection",
        "monthly_alerts": alerts_count,
        "budget_violation_count": len(violations) if violations is not None else None,
        "flagged_months": alerts,
        "top_budget_violations": _records(
            violations.sort_values("excess_spend_usd", ascending=False) if "excess_spend_usd" in violations else violations,
            ["month", "channel", "excess_spend_usd", "severity"], 5
        ) if violations is not None else [],
        "errors": [message for message in (monthly_error, violation_error) if message],
    }


def load_lead_priorities(repo: ReportRepository) -> dict:
    predictions, error = _optional(repo, "predictions")
    if predictions is None:
        return {"status": "UNAVAILABLE", "error": error, "pending_leads": None,
                "high_priority": None, "priority_counts": {}}
    if predictions["lead_id"].isna().any() or predictions["lead_id"].duplicated().any():
        return {"status": "REVIEW", "error": "Missing or duplicate lead identifiers.",
                "pending_leads": None, "high_priority": None, "priority_counts": {}}
    values = predictions.priority.astype(str).str.strip().str.casefold()
    counts = {str(k): int(v) for k, v in values.value_counts().items()}
    invalid = set(counts) - {"high", "medium", "low"}
    if invalid:
        return {"status": "REVIEW", "error": f"Unknown priority labels: {sorted(invalid)}",
                "pending_leads": None, "high_priority": None, "priority_counts": {}}
    return {"status": "READY", "scope": "Frozen model pending-lead export",
            "pending_leads": len(predictions), "high_priority": counts.get("high", 0),
            "priority_counts": counts}


def load_growth(repo: ReportRepository) -> dict:
    budget, budget_error = _optional(repo, "budget")
    targets, target_error = _optional(repo, "targets")
    forecast, forecast_error = _optional(repo, "quarter")
    baseline = _number_sum(budget, "baseline_usd") if budget is not None else None
    proposed = _number_sum(budget, "proposed_usd") if budget is not None else None
    reconciled = (math.isclose(baseline, proposed, abs_tol=0.01, rel_tol=0.0)
                  if baseline is not None and proposed is not None else None)
    if budget is not None and (baseline is None or proposed is None):
        budget_error = "Budget export contains invalid or missing amounts."
    reallocated = None
    if budget is not None and reconciled is True:
        changes = pd.to_numeric(budget.proposed_usd, errors="coerce") - pd.to_numeric(budget.baseline_usd, errors="coerce")
        reallocated = round(float(changes.clip(lower=0).sum()), 2)
    return {
        "scope": "Q1 2026 simulated planning scenarios; no observed growth claim",
        "baseline_budget_usd": baseline,
        "proposed_budget_usd": proposed,
        "budget_reconciliation": reconciled,
        "reallocated_budget_usd": reallocated,
        "estimated_lead_change": _number_sum(budget, "estimated_lead_change") if budget is not None else None,
        "estimated_customer_change": _number_sum(budget, "estimated_customer_change") if budget is not None else None,
        "kpi_targets": _records(targets, ["metric", "base_forecast", "management_target",
                                          "target_growth_pct", "required_improvement"]) if targets is not None else [],
        "quarterly_forecast": _records(forecast, ["metric", "model", "lower_scenario",
                                                 "base_forecast", "upper_scenario"]) if forecast is not None else [],
        "errors": [message for message in (budget_error, target_error, forecast_error) if message],
    }


def build_briefing(repo: ReportRepository) -> dict:
    overview = load_overview(repo)
    risk = load_risk(repo)
    leads = load_lead_priorities(repo)
    growth = load_growth(repo)
    review = []
    if risk["monthly_alerts"] is not None and risk["monthly_alerts"] > 0:
        review.append("Review the flagged historical monitoring months.")
    if risk["budget_violation_count"] is not None and risk["budget_violation_count"] > 0:
        review.append("Investigate recorded budget violations.")
    if growth["budget_reconciliation"] is not True:
        review.append("Verify the proposed and baseline budget totals.")
    if risk["errors"] or leads["status"] != "READY" or growth["errors"]:
        review.append("Resolve unavailable or invalid analytical exports.")
    if leads["high_priority"]:
        review.append("Review high-priority pending leads with the sales team.")
    # This is an internal human-reviewed brief, not an automatic intervention.
    return {"organization": "IM Cloud Technologies",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "overview": overview, "risk": risk, "lead_priorities": leads, "growth_plan": growth,
            "requires_review": bool(review), "review_items": review,
            "disclaimer": "Simulated historical and predicted outcomes. No autonomous budget, marketing or sales action."}


def create_app(root: Path = ROOT) -> FastAPI:
    repo = ReportRepository(root)
    api = FastAPI(title="IM Cloud Marketing Growth Intelligence API",
                  version="1.0.0",
                  description="Local read-only analytical endpoints and on-demand management briefing export.")
    api.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])

    @api.get("/health")
    def health():
        try:
            overview = load_overview(repo)
        except HTTPException as exc:
            raise HTTPException(503, detail="Required historical export is not ready.") from exc
        inventory = repo.inventory()
        ready = int(inventory.status.eq("READY").sum())
        return {"status": "ok", "history_months": overview["months"],
                "ready_reports": ready, "reports_for_review": len(inventory) - ready,
                "scope": "Local analytical exports"}

    @api.get("/api/v1/overview")
    def overview(year: Annotated[int | None, Query(ge=2000, le=2100)] = None):
        return load_overview(repo, year)

    @api.get("/api/v1/risk")
    def risk():
        return load_risk(repo)

    @api.get("/api/v1/lead-priorities")
    def lead_priorities():
        return load_lead_priorities(repo)

    @api.get("/api/v1/growth-plan")
    def growth_plan():
        return load_growth(repo)

    @api.get("/api/v1/briefing")
    def briefing():
        return build_briefing(repo)

    @api.post("/api/v1/briefings", status_code=201)
    def save_briefing(x_imcloud_client: Annotated[str | None, Header()] = None):
        # This identifying header prevents a simple cross-origin form POST.
        # It is not authentication. Run on loopback only.
        if x_imcloud_client != "n8n":
            raise HTTPException(403, detail="X-IMCloud-Client: n8n is required.")
        content = build_briefing(repo)
        folder = repo.root / "reports" / "management" / "automated"
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        path = folder / f"briefing_{stamp}_{uuid4().hex[:10]}.json"
        # Exclusive creation prevents overwriting a previous audit record.
        with path.open("x", encoding="utf-8") as handle:
            json.dump(content, handle, ensure_ascii=False, indent=2, allow_nan=False)
        return {"status": "created", "report_path": path.relative_to(repo.root).as_posix(),
                "requires_review": content["requires_review"],
                "monthly_alerts": content["risk"]["monthly_alerts"],
                "budget_violation_count": content["risk"]["budget_violation_count"],
                "high_priority_leads": content["lead_priorities"]["high_priority"],
                "review_items": content["review_items"], "generated_at_utc": content["generated_at_utc"]}

    return api


app = create_app()
