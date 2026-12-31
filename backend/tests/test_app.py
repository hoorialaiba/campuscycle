"""Core workflow tests. Run from backend/:  pytest
They use the real data file if present and force the offline, no-LLM mode."""
import os

os.environ.update(EMBEDDINGS="hashing", LLM_PROVIDER="none")

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app import config
from app.data import clean
from app.main import app

needs_data = pytest.mark.skipif(not config.DATA_PATH.exists(), reason="data/raw/train.csv not present")


def frame(**override):
    row = dict(datetime="2011-01-01 00:00:00", season=1, holiday=0, workingday=0, weather=1, temp=10.0,
               atemp=12.0, humidity=50, windspeed=5.0, casual=2, registered=3, count=5)
    return pd.DataFrame([row, {**row, "datetime": "2011-01-01 01:00:00", **override}])


def test_cleaning_drops_duplicates_and_bad_totals():
    assert len(clean(frame(datetime="2011-01-01 00:00:00"))[0]) == 1
    assert len(clean(frame(count=99))[0]) == 1


def test_cleaning_interpolates_zero_humidity():
    assert clean(frame(humidity=0))[0]["humidity"].tolist() == [50, 50]


def test_cleaning_reports_missing_columns():
    with pytest.raises(ValueError):
        clean(frame().drop(columns="count"))


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


SCENARIO = dict(date="2012-09-12", hour=17, weather=1, temp=25, humidity=55, windspeed=10, holiday=False)


@needs_data
def test_summary_and_filters(client):
    everything = client.get("/api/summary").json()
    rainy = client.get("/api/summary", params={"weather": 3}).json()
    assert 0 < rainy["kpis"]["rows"] < everything["kpis"]["rows"]
    assert len(everything["heatmap"]) == 168
    assert client.get("/api/summary", params={"start": "2030-01-01"}).json() == {"empty": True}
    assert client.get("/api/summary", params={"season": 9}).status_code == 422


@needs_data
def test_records_sorted_and_paged(client):
    rows = client.get("/api/records", params={"sort": "count", "size": 5}).json()["rows"]
    assert len(rows) == 5 and rows[0]["count"] >= rows[-1]["count"]


@needs_data
def test_predict_and_simulate(client):
    rush = client.post("/api/predict", json=SCENARIO).json()
    night = client.post("/api/predict", json={**SCENARIO, "hour": 3}).json()
    assert rush["prediction"] > night["prediction"] >= 0 and rush["workingday"] == 1
    sim = client.post("/api/simulate", json={"baseline": SCENARIO, "scenario": {**SCENARIO, "weather": 3}}).json()
    assert len(sim["hours"]) == 24 and sim["scenario_total"] < sim["baseline_total"]
    assert client.post("/api/predict", json={**SCENARIO, "hour": 24}).status_code == 422


@needs_data
def test_model_is_chronological(client):
    split = client.get("/api/model").json()["split"]
    assert split["train_end"] < split["test_start"]


@needs_data
def test_assistant_cites_or_declines(client):
    good = client.post("/api/ask", json={"question": "What is the peak hour on working days?"}).json()
    assert good["sources"] and good["route"] == "analytics"
    bad = client.post("/api/ask", json={"question": "Recipe for chocolate cake frosting"}).json()
    assert bad["mode"] == "declined" and bad["sources"] == []


@needs_data
@pytest.mark.parametrize("question, scope", [
    ("What was the busiest hour in December 2011?", "December 2011 (records from 2011-12-01 to 2011-12-19)"),
    ("Busiest hour on 2012-07-04?", "4 July 2012"),
    ("How many rentals were there in 2013?", "2013 (no records)"),
    ("What is the peak hour?", "all data"),
    ("How may rain affect demand?", "all data"),
])
def test_assistant_uses_the_period_in_the_question(client, question, scope):
    reply = client.post("/api/ask", json={"question": question}).json()
    assert reply["answer"].startswith("Dataset figures cover: " + scope)


@needs_data
def test_period_figures_match_the_data(client):
    from app.data import load

    df = load()[0]
    month = df[(df.year == 2011) & (df.month == 12) & (df.workingday == 1)]
    hourly = month.groupby("hour")["count"].mean().round(1)
    reply = client.post("/api/ask", json={"question": "Busiest hour in Dec 2011?"}).json()
    assert f"busiest hour is {hourly.idxmax()}:00 (average {hourly.max()}" in reply["answer"]
