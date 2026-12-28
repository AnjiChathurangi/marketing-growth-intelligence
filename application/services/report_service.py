"""Read the existing analytical exports used by the Streamlit application."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from shutil import copy2
import argparse
import re

import pandas as pd


@dataclass(frozen=True)
class ReportSpec:
    folder: str
    names: tuple[str, ...]
    required: tuple[str, ...] = ()


# The directory bounds prevent similarly named GA4 and simulation exports
# from being confused. Alternative names cover existing report revisions.
REPORTS = {
    "history": ReportSpec("forecasting", ("historical_monthly_metrics",),
        ("month", "sessions", "new_leads", "opportunities", "new_customers",
         "collected_usd", "mrr_usd")),
    "channels": ReportSpec("analytics/eda", ("channel_analysis",), ("channel",)),
    "devices": ReportSpec("analytics/eda", ("device_analysis",), ("device",)),
    "journey": ReportSpec("analytics/customer_journey",
        ("customer_funnel", "journey_funnel", "journey_funnel_metrics", "funnel_performance", "funnel_metrics", "funnel_analysis", "funnel_summary", "funnel"), ("stage", "stage_count")),
    "attribution": ReportSpec("analytics/attribution",
        ("channel_attribution_comparison", "channel_attribution", "attribution_comparison", "channel_comparison"),
        ("channel", "first_touch", "last_touch")),
    "saas": ReportSpec("analytics/crm_saas", ("monthly_saas_metrics",),
        ("month", "closing_customers", "closing_mrr_usd")),
    "cohort": ReportSpec("analytics/crm_saas", ("weighted_cohort_retention",),
        ("cohort_age", "weighted_retention_pct")),
    "economics": ReportSpec("analytics/crm_saas", ("channel_acquisition_economics",), ("channel",)),
    "payments": ReportSpec("analytics/crm_saas", ("payment_recovery_scenarios",)),
    "email": ReportSpec("analytics/digital_marketing", ("email_summary",)),
    "seo": ReportSpec("analytics/digital_marketing", ("seo_keyword_opportunities",), ("keyword",)),
    "social": ReportSpec("analytics/digital_marketing", ("social_platform_performance",),
        ("platform", "engagement_rate_pct")),
    "competitors": ReportSpec("analytics/digital_marketing", ("competitor_latest_benchmark",)),
    "experiments": ReportSpec("experiments", ("statistical_test_results",), ("experiment_name",)),
    "sample_size": ReportSpec("experiments", ("sample_size_planning",)),
    "predictions": ReportSpec("models", ("pending_lead_scores", "pending_lead_predictions",
        "lead_predictions", "scored_pending_leads", "scored_leads", "lead_scores"), ("lead_id", "priority")),
    "importance": ReportSpec("models", ("shap_feature_importance", "grouped_shap_importance",
        "feature_importance", "grouped_feature_importance", "shap_importance"), ("feature",)),
    "evaluation": ReportSpec("models", ("evaluation_metrics", "model_evaluation_metrics", "model_performance", "model_metrics"), ("partition", "roc_auc", "average_precision")),
    "capacity": ReportSpec("models", ("sales_capacity_analysis", "capacity_analysis",
        "sales_capacity_scenarios"), ("capacity_pct",)),
    "forecast": ReportSpec("forecasting", ("monthly_forecasts",), ("target", "base_forecast")),
    "quarter": ReportSpec("forecasting", ("quarterly_forecast_summary",), ("metric", "base_forecast")),
    "holdout": ReportSpec("forecasting", ("holdout_metrics",), ("target",)),
    "budget": ReportSpec("analytics/optimization", ("channel_budget_allocation", "budget_recommendations",
        "channel_budget_recommendations", "optimized_budgets", "budget_allocation"), ("channel", "baseline_usd", "proposed_usd")),
    "anomalies": ReportSpec("analytics", ("monthly_risk_monitoring", "monthly_anomalies",
        "monthly_risk_alerts", "anomaly_detection_results", "monthly_anomaly_scores", "monthly_alerts"), ("month", "risk_score")),
    "violations": ReportSpec("analytics", ("budget_violations", "budget_violation_report"), ("month", "channel", "excess_spend_usd")),
    "targets": ReportSpec("management/q1_2026", ("quarterly_kpi_targets",), ("metric",)),
    "roadmap": ReportSpec("management/q1_2026", ("experiment_roadmap",)),
    "initiatives": ReportSpec("management/q1_2026", ("management_recommendations", "management_initiatives",
        "growth_recommendations", "quarterly_growth_actions", "growth_action_plan")),
    "ga4": ReportSpec("analytics/ga4", ("channel_performance",), ("channel", "sessions")),
    "ga4_reconciliation": ReportSpec("analytics/ga4", ("traffic_reconciliation",)),
}


def normalize_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(value).strip().casefold()).strip("_")


def read_csv(path: Path, required: tuple[str, ...] = ()) -> pd.DataFrame:
    frame = pd.read_csv(path, encoding="utf-8-sig")
    frame.columns = [normalize_name(c) for c in frame.columns]
    if frame.columns.duplicated().any():
        raise ValueError(f"Duplicate column names in {path.name}")
    missing = sorted(set(required) - set(frame.columns))
    if missing:
        raise ValueError(f"{path.name} is missing columns: {', '.join(missing)}")
    return frame


class ReportRepository:
    def __init__(self, root: Path):
        self.root = Path(root).resolve()
        self.reports = self.root / "reports"
        self.snapshot = self.root / "application" / "assets" / "report_snapshot"

    def locate(self, key: str) -> Path:
        spec = REPORTS[key]
        for base in (self.reports, self.snapshot):
            directory = base / spec.folder
            if not directory.is_dir():
                continue
            matches = sorted(directory.rglob("*.csv"))
            for name in spec.names:
                direct = directory / f"{name}.csv"
                if direct.is_file():
                    return direct
                found = [p for p in matches if normalize_name(p.stem) == name]
                if len(found) == 1:
                    return found[0]
                if len(found) > 1:
                    raise ValueError(f"Multiple matches for {key}: {[str(p.relative_to(base)) for p in found]}")
            # If a report was renamed, a unique schema match within its
            # own reporting directory is safe. Never guess among multiple files.
            if len(spec.required) >= 2:
                compatible = []
                for path in matches:
                    try:
                        columns = {normalize_name(c) for c in pd.read_csv(path, nrows=0, encoding="utf-8-sig").columns}
                    except (ValueError, pd.errors.ParserError, UnicodeError):
                        continue
                    if set(spec.required) <= columns:
                        compatible.append(path)
                if len(compatible) == 1:
                    return compatible[0]
        raise FileNotFoundError(f"{key}: expected one of {', '.join(n+'.csv' for n in spec.names)} in reports/{spec.folder}/")

    def load(self, key: str) -> pd.DataFrame:
        return read_csv(self.locate(key), REPORTS[key].required)

    def inventory(self) -> pd.DataFrame:
        rows = []
        for key in REPORTS:
            try:
                path = self.locate(key)
                frame = read_csv(path, REPORTS[key].required)
                rows.append({"report": key, "status": "READY",
                             "rows": len(frame), "source": path.relative_to(self.root).as_posix()})
            except (FileNotFoundError, ValueError, pd.errors.ParserError) as exc:
                rows.append({"report": key, "status": "REVIEW", "rows": None, "source": str(exc)})
        return pd.DataFrame(rows)

    def export_snapshot(self) -> int:
        """Copy validated, aggregate CSVs for a portable portfolio deployment."""
        count = 0
        for key in REPORTS:
            if key == "predictions":
                # Keep individual lead records local. Aggregate scoring
                # artifacts can be shared using the remaining report keys.
                continue
            try:
                path = self.locate(key)
                read_csv(path, REPORTS[key].required)
            except (ValueError, FileNotFoundError, pd.errors.ParserError):
                continue
            target = self.snapshot / REPORTS[key].folder / path.name
            if path == target:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            copy2(path, target)
            count += 1
        return count


def safe_ratio(numerator: float, denominator: float) -> float | None:
    return float(numerator / denominator) if denominator > 0 else None


def prepare_history(frame: pd.DataFrame) -> pd.DataFrame:
    """Preserve monthly grain, fail clearly for corrupted inputs."""
    required = REPORTS["history"].required
    missing = sorted(set(required) - set(frame.columns))
    if missing:
        raise ValueError(f"Missing historical metrics: {missing}")
    result = frame.copy()
    result["month"] = pd.to_datetime(result["month"], errors="raise").dt.to_period("M").dt.to_timestamp()
    if result["month"].isna().any() or result["month"].duplicated().any():
        raise ValueError("History must contain exactly one row per reporting month.")
    for field in required[1:]:
        result[field] = pd.to_numeric(result[field], errors="raise")
        if result[field].isna().any() or (result[field] < 0).any() or result[field].isin([float("inf"), -float("inf")]).any():
            raise ValueError(f"Invalid value in {field}")
    return result.sort_values("month").reset_index(drop=True)


def summarize_history(frame: pd.DataFrame) -> dict:
    data = prepare_history(frame)
    if data.empty:
        raise ValueError("Select at least one reporting month.")
    summary = {name: float(data[name].sum()) for name in
               ("sessions", "new_leads", "opportunities", "new_customers", "collected_usd")}
    summary["closing_mrr"] = float(data.iloc[-1]["mrr_usd"])
    summary["closing_month"] = data.iloc[-1]["month"].strftime("%b %Y")
    summary["session_to_lead"] = safe_ratio(summary["new_leads"], summary["sessions"])
    summary["period_lead_to_customer"] = safe_ratio(summary["new_customers"], summary["new_leads"])
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect marketing dashboard data.")
    parser.add_argument("--snapshot", action="store_true", help="Copy available aggregate reports to application/assets/report_snapshot.")
    args = parser.parse_args()
    repo = ReportRepository(Path(__file__).resolve().parents[2])
    inventory = repo.inventory()
    print(inventory.to_string(index=False))
    print("\nReady:", (inventory.status == "READY").sum(), "/", len(inventory))
    try:
        print("Historical reconciliation:", summarize_history(repo.load("history")))
    except (ValueError, FileNotFoundError) as exc:
        print("Historical data requires review:", exc)
        raise SystemExit(1)
    if args.snapshot:
        print("Snapshot files copied:", repo.export_snapshot())
