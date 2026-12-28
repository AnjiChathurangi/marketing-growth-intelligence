"""Offline tests; Gemini is injected as a fake client (no paid API calls)."""
import json
from types import SimpleNamespace

import pandas as pd
import pytest

from application.services.report_service import ReportRepository
from src.ai.growth_advisor import (
    PENDING, build_advice, generate_actions, gemini_rank,
    number, render_markdown, save_advice, validate_order,
)
from src.automation.reporting_api import build_briefing


def write(root, relative, data):
    path = root / "reports" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(data).to_csv(path, index=False)
    return path


@pytest.fixture
def repo(tmp_path):
    write(tmp_path, "forecasting/historical_monthly_metrics.csv",
          {"month": ["2025-01-01"], "sessions": [100], "new_leads": [20],
           "opportunities": [10], "new_customers": [5], "collected_usd": [5000], "mrr_usd": [1000]})
    write(tmp_path, "analytics/anomalies/monthly_risk_monitoring.csv",
          {"month": ["2025-01-01", "2025-02-01"], "risk_score": [.1, -.2],
           "severity": ["High", "Normal"]})
    write(tmp_path, "analytics/anomalies/budget_violations.csv",
          {"month": ["2025-01-01"], "channel": ["Email"], "excess_spend_usd": [10]})
    write(tmp_path, "models/pending_lead_scores.csv",
          {"lead_id": [91, 92], "priority": ["High", "Low"]})
    write(tmp_path, "analytics/optimization/channel_budget_allocation.csv",
          {"channel": ["Email", "Search"], "baseline_usd": [100, 100],
           "proposed_usd": [110, 90], "estimated_lead_change": [2, -1]})
    write(tmp_path, "management/q1_2026/quarterly_kpi_targets.csv",
          {"metric": ["New Leads"], "management_target": [130]})
    write(tmp_path, "forecasting/quarterly_forecast_summary.csv",
          {"metric": ["New Leads"], "base_forecast": [100], "upper_scenario": [120]})
    write(tmp_path, "experiments/statistical_test_results.csv",
          {"experiment_name": ["Form", "Chat"], "absolute_uplift_pp": [4, 2],
           "recommendation": ["Rollout candidate", "Inconclusive"],
           "adjusted_significant": [True, False]})
    write(tmp_path, "forecasting/holdout_metrics.csv",
          {"target": ["sessions"], "improvement_vs_naive_pct": [-4]})
    write(tmp_path, "analytics/attribution/channel_attribution_comparison.csv",
          {"channel": ["Email", "Search"], "first_touch": [1000, 2000],
           "last_touch": [1500, 1500]})
    write(tmp_path, "analytics/crm_saas/payment_recovery_scenarios.csv",
          {"recovery_rate_pct": [25], "potential_recovery_usd": [100]})
    return ReportRepository(tmp_path)


def indexed(repo):
    return {row["action_id"]: row for row in build_advice(repo)["actions"]}


@pytest.mark.parametrize("invalid", [None, True, "bad", float("inf"), float("nan")])
def test_invalid_number(invalid):
    assert number(invalid) is None


def test_eight_actions(repo):
    assert len(indexed(repo)) == 8


def test_no_validation_warnings(repo):
    assert build_advice(repo)["validation_notices"] == []


def test_historical_alert_count(repo):
    assert "1 historical" in indexed(repo)["risk_months"]["finding"]


def test_budget_violation_count(repo):
    assert "1 historical" in indexed(repo)["budget_control"]["finding"]


def test_budget_amounts(repo):
    finding = indexed(repo)["budget_allocation"]["finding"]
    assert "$10.00" in finding and "$200.00" in finding and "+1.00" in finding


def test_budget_mismatch_blocks_action(repo):
    write(repo.root, "analytics/optimization/channel_budget_allocation.csv",
          {"channel":["Email"], "baseline_usd":[100], "proposed_usd":[110]})
    records = indexed(repo)
    assert "budget_allocation" not in records
    assert "data_quality" in records


def test_lead_counts(repo):
    assert "1 of 2" in indexed(repo)["lead_priority"]["finding"]


def test_no_individual_leads(repo):
    assert "lead_id" not in json.dumps(build_advice(repo))


def test_candidate_selection(repo):
    finding = indexed(repo)["experiment_rollout"]["finding"]
    assert "Form" in finding and "Chat" not in finding


def test_forecast_review(repo):
    finding = indexed(repo)["forecast_review"]["finding"]
    assert "sessions" in finding and "New Leads" in finding


def test_attribution_difference(repo):
    assert "$500.00" in indexed(repo)["attribution_review"]["finding"]


def test_recovery_scenario(repo):
    assert "$100.00" in indexed(repo)["payment_recovery"]["finding"]


def test_results_not_claimed(repo):
    assert all(row["measured_result"] == PENDING for row in indexed(repo).values())


def test_missing_report_visible(repo):
    repo.locate("experiments").unlink()
    report = build_advice(repo)
    assert report["validation_notices"]
    assert report["actions"][0]["action_id"] == "data_quality"
    assert "experiment_rollout" not in {a["action_id"] for a in report["actions"]}


def test_rules_provider(repo):
    result = build_advice(repo)
    assert result["provider"] == "rules" and result["gemini_model"] is None
    assert result["requires_review"]


def test_permutation(repo):
    actions, _ = generate_actions(build_briefing(repo), repo)
    ids = [a["action_id"] for a in reversed(actions)]
    output = validate_order(json.dumps({"ordered_action_ids": ids}), actions)
    assert [a["action_id"] for a in output] == ids


@pytest.mark.parametrize("response", [
    '{"ordered_action_ids":[]}',
    '{"ordered_action_ids":["invented"]}',
    '{"ordered_action_ids":["a","a"]}',
    '{"ordered_action_ids":["a","b"],"extra":1}',
    '{"ordered_action_ids":"a,b"}',
    '["a","b"]',
    '{}',
    'not JSON',
    None,
])
def test_invalid_ai_result(response):
    with pytest.raises(ValueError):
        validate_order(response, [{"action_id":"a"}, {"action_id":"b"}])


def test_data_quality_remains_first():
    actions = [{"action_id":"a"}, {"action_id":"data_quality"}]
    ranked = validate_order('{"ordered_action_ids":["a","data_quality"]}', actions)
    assert ranked[0]["action_id"] == "data_quality"


def test_mock_gemini(repo):
    actions, _ = generate_actions(build_briefing(repo), repo)
    ids = [a["action_id"] for a in reversed(actions)]
    def create(**kwargs):
        assert "lead_id" not in kwargs["input"]
        assert kwargs["model"] == "example-model"
        return SimpleNamespace(output_text=json.dumps({"ordered_action_ids":ids}))
    client = SimpleNamespace(interactions=SimpleNamespace(create=create))
    report = build_advice(repo, "gemini", "example-model", client)
    assert report["provider"] == "gemini"
    assert [a["action_id"] for a in report["actions"]] == ids
    assert all(a["measured_result"] == PENDING for a in report["actions"])


def test_gemini_requires_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        gemini_rank([{"action_id":"a","finding":"test"}], "example-model")


def test_gemini_requires_model():
    with pytest.raises(ValueError, match="GEMINI_MODEL"):
        gemini_rank([{"action_id":"a","finding":"test"}], None)


def test_markdown_framework(repo):
    rendered = render_markdown(build_advice(repo))
    for heading in ("Finding", "Reason", "Recommendation", "Target", "Action", "Measured Result"):
        assert f"**{heading}:**" in rendered


def test_reports_saved(repo):
    report = build_advice(repo)
    json_path, md_path = save_advice(report, repo.root)
    assert json.loads(json_path.read_text(encoding="utf-8")) == report
    assert "Management recommendations" in md_path.read_text(encoding="utf-8")
    assert save_advice(report, repo.root)[0] != json_path
