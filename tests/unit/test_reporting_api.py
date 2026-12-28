from pathlib import Path
import json

import pandas as pd
import pytest
import asyncio
import httpx

from src.automation.reporting_api import create_app

class ApiClient:
    """Use HTTPX ASGI transport without opening a network port."""
    def __init__(self, app):
        self.app = app

    def request(self, method, url, **kwargs):
        async def run():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=self.app),
                base_url="http://testserver"
            ) as client:
                return await client.request(method, url, **kwargs)
        return asyncio.run(run())

    def get(self, url, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url, **kwargs):
        return self.request("POST", url, **kwargs)


HEADERS = {"X-IMCloud-Client": "n8n"}


def write(root, relative, values):
    path = root / "reports" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(values).to_csv(path, index=False)
    return path


@pytest.fixture
def project(tmp_path):
    write(tmp_path, "forecasting/historical_monthly_metrics.csv",
          {"month": ["2024-12-01", "2025-01-01"], "sessions": [100, 200],
           "new_leads": [10, 40], "opportunities": [4, 20], "new_customers": [2, 5],
           "collected_usd": [1500, 2500], "mrr_usd": [500, 700]})
    write(tmp_path, "analytics/anomalies/monthly_risk_monitoring.csv",
          {"month": ["2025-10-01", "2025-11-01"], "risk_score": [.02, -.02],
           "severity": ["High", "Normal"]})
    write(tmp_path, "analytics/anomalies/budget_violations.csv",
          {"month": ["2025-07-01"], "channel": ["Email"], "excess_spend_usd": [10]})
    write(tmp_path, "models/pending_lead_scores.csv",
          {"lead_id": [1, 2, 3], "priority": ["High", "Medium", "Low"]})
    write(tmp_path, "analytics/optimization/channel_budget_allocation.csv",
          {"channel": ["Email", "Google Ads"], "baseline_usd": [100, 100],
           "proposed_usd": [110, 90], "estimated_lead_change": [2, -1]})
    write(tmp_path, "management/q1_2026/quarterly_kpi_targets.csv",
          {"metric": ["New Leads"], "base_forecast": [100], "management_target": [105]})
    write(tmp_path, "forecasting/quarterly_forecast_summary.csv",
          {"metric": ["New Leads"], "base_forecast": [100]})
    return tmp_path


@pytest.fixture
def client(project):
    return ApiClient(create_app(project))


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_health_missing(tmp_path):
    assert ApiClient(create_app(tmp_path)).get("/health").status_code == 503

def test_overview_totals(client):
    data = client.get("/api/v1/overview").json()["metrics"]
    assert data["collected_usd"] == 4000
    assert data["closing_mrr"] == 700

def test_year_filter(client):
    data = client.get("/api/v1/overview?year=2025").json()
    assert data["months"] == 1
    assert data["metrics"]["sessions"] == 200

def test_year_not_found(client):
    assert client.get("/api/v1/overview?year=2026").status_code == 404

def test_year_invalid(client):
    assert client.get("/api/v1/overview?year=abc").status_code == 422

def test_historical_ratio(client):
    assert client.get("/api/v1/overview").json()["metrics"]["session_to_lead"] == pytest.approx(50/300)

def test_risk_alerts_only(client):
    risk = client.get("/api/v1/risk").json()
    assert risk["monthly_alerts"] == 1
    assert risk["budget_violation_count"] == 1

def test_missing_risk(client, project):
    (project/"reports/analytics/anomalies/monthly_risk_monitoring.csv").unlink()
    result = client.get("/api/v1/risk").json()
    assert result["monthly_alerts"] is None
    assert result["errors"]

def test_unknown_risk_classification(client, project):
    write(project, "analytics/anomalies/monthly_risk_monitoring.csv",
          {"month":["2025-10-01"],"risk_score":[0.2]})
    assert client.get("/api/v1/risk").json()["monthly_alerts"] is None

def test_priorities_aggregate(client):
    data = client.get("/api/v1/lead-priorities").json()
    assert data["pending_leads"] == 3
    assert data["high_priority"] == 1
    assert "lead_id" not in json.dumps(data)

def test_duplicate_lead(client, project):
    write(project,"models/pending_lead_scores.csv",
          {"lead_id":[1,1],"priority":["High","High"]})
    assert client.get("/api/v1/lead-priorities").json()["status"] == "REVIEW"

def test_budget_reconciliation(client):
    data = client.get("/api/v1/growth-plan").json()
    assert data["budget_reconciliation"] is True
    assert data["reallocated_budget_usd"] == 10
    assert data["estimated_lead_change"] == 1

def test_mismatched_budget(client, project):
    write(project,"analytics/optimization/channel_budget_allocation.csv",
          {"channel":["Email"],"baseline_usd":[100],"proposed_usd":[101]})
    data=client.get("/api/v1/growth-plan").json()
    assert data["budget_reconciliation"] is False
    assert data["reallocated_budget_usd"] is None

def test_read_only_briefing(client, project):
    data = client.get("/api/v1/briefing").json()
    assert data["requires_review"]
    assert not (project/"reports/management/automated").exists()

def test_post_requires_header(client):
    assert client.post("/api/v1/briefings").status_code == 403

def test_saved_briefing(client, project):
    response = client.post("/api/v1/briefings",headers=HEADERS)
    assert response.status_code == 201
    path = project/response.json()["report_path"]
    assert path.is_file()
    content = json.loads(path.read_text(encoding="utf-8"))
    assert content["overview"]["metrics"]["collected_usd"] == 4000

def test_separate_audit_files(client, project):
    first=client.post("/api/v1/briefings",headers=HEADERS).json()
    second=client.post("/api/v1/briefings",headers=HEADERS).json()
    assert first["report_path"] != second["report_path"]
    assert (project/first["report_path"]).exists()
    assert (project/second["report_path"]).exists()

def test_no_writes_if_history_missing(client, project):
    (project/"reports/forecasting/historical_monthly_metrics.csv").unlink()
    assert client.post("/api/v1/briefings",headers=HEADERS).status_code == 503
    assert not (project/"reports/management/automated").exists()

def test_untrusted_host(client):
    response=client.get("/health",headers={"Host":"example.invalid"})
    assert response.status_code == 400
