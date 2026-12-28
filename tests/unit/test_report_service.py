from pathlib import Path
import pandas as pd
import pytest

from application.services.report_service import (
    ReportRepository, prepare_history, summarize_history, safe_ratio, read_csv
)


def history():
    return pd.DataFrame({
        "month":["2025-01-01","2025-02-01"],
        "sessions":[100,200], "new_leads":[10,40],
        "opportunities":[4,12], "new_customers":[2,6],
        "collected_usd":[1000,1500], "mrr_usd":[400,650]
    })


def test_weighted_period_ratio():
    assert summarize_history(history())["session_to_lead"] == pytest.approx(50/300)

def test_closing_mrr():
    result = summarize_history(history().iloc[::-1])
    assert result["closing_mrr"] == 650
    assert result["collected_usd"] == 2500

def test_zero_denominator():
    assert safe_ratio(1,0) is None

def test_duplicate_month():
    with pytest.raises(ValueError,match="one row"):
        prepare_history(pd.concat([history(),history().iloc[[0]]]))

def test_negative_observation():
    frame=history()
    frame.loc[0,"sessions"]=-1
    with pytest.raises(ValueError,match="Invalid value"):
        prepare_history(frame)

def test_empty_selection():
    with pytest.raises(ValueError,match="at least one"):
        summarize_history(history().iloc[0:0])

def test_missing_csv(tmp_path):
    with pytest.raises(FileNotFoundError):
        ReportRepository(tmp_path).load("history")

def test_locate_and_snapshot(tmp_path):
    repo=ReportRepository(tmp_path)
    source=tmp_path/"reports/forecasting/historical_monthly_metrics.csv"
    source.parent.mkdir(parents=True)
    history().to_csv(source,index=False)
    assert repo.locate("history")==source
    assert repo.export_snapshot()==1
    source.unlink()
    assert len(repo.load("history"))==2

def test_ga4_and_simulation_separate(tmp_path):
    path=tmp_path/"reports/analytics/ga4/channel_performance.csv"
    path.parent.mkdir(parents=True)
    pd.DataFrame({"channel":["Direct"],"sessions":[10]}).to_csv(path,index=False)
    repo=ReportRepository(tmp_path)
    assert len(repo.load("ga4"))==1
    with pytest.raises(FileNotFoundError):
        repo.load("channels")

def test_missing_columns(tmp_path):
    path=tmp_path/"test.csv"
    pd.DataFrame({"a":[1]}).to_csv(path,index=False)
    with pytest.raises(ValueError,match="missing columns"):
        read_csv(path,("b",))
