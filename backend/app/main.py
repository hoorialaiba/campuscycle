"""FastAPI application. Run from the backend folder: uvicorn app.main:app --reload"""
import datetime as dt
import logging
from contextlib import asynccontextmanager

import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import analytics, config
from .data import load
from .model import DemandModel
from .rag import Assistant

state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    if config.DATA_PATH.exists():
        df, cleaning_log = load()
        state.update(df=df, log=cleaning_log, model=DemandModel(df),
                     assistant=Assistant(df))
    else:  # start anyway, so the file can be uploaded to the running service's volume
        logging.warning("Dataset not found at %s. Upload train.csv, then restart.", config.DATA_PATH)
    yield
    state.clear()


app = FastAPI(title="CampusCycle API", version="1.0", lifespan=lifespan)


@app.middleware("http")
async def require_data(request: Request, call_next):
    if not state and request.url.path.startswith("/api/") and request.url.path != "/api/health":
        return JSONResponse({"detail": "Dataset not uploaded yet"}, status_code=503)
    return await call_next(request)


app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["GET", "POST"],
                   allow_headers=["*"])


@app.get("/api/health")
def health():
    if not state:
        return {"status": "waiting_for_data"}
    a = state["assistant"]
    return {"status": "ok", "rows": len(state["df"]), "embeddings": a.embedding_name, "llm": a.llm_name,
            "chunks": a.n_chunks}


@app.get("/api/meta")
def meta():
    df = state["df"]
    return {"first_date": df["date"].min(), "last_date": df["date"].max(),
            "cleaning_log": state["log"]}


def filtered(start: dt.date | None, end: dt.date | None, season, weather, workingday):
    return analytics.filter_frame(state["df"], start and start.isoformat(), end and end.isoformat(),
                                  season, weather, workingday)


@app.get("/api/summary")
def summary(start: dt.date | None = None, end: dt.date | None = None,
            season: int | None = Query(None, ge=1, le=4), weather: int | None = Query(None, ge=1, le=4),
            workingday: int | None = Query(None, ge=0, le=1)):
    return analytics.summary(filtered(start, end, season, weather, workingday))


@app.get("/api/records")
def records(start: dt.date | None = None, end: dt.date | None = None,
            season: int | None = Query(None, ge=1, le=4), weather: int | None = Query(None, ge=1, le=4),
            workingday: int | None = Query(None, ge=0, le=1),
            page: int = Query(1, ge=1), size: int = Query(15, ge=1, le=100),
            sort: str = "datetime", order: str = Query("desc", pattern="^(asc|desc)$"),
            search: str = Query("", max_length=20)):
    return analytics.records(filtered(start, end, season, weather, workingday), page, size, sort, order, search)


class Scenario(BaseModel):
    date: dt.date
    hour: int = Field(ge=0, le=23)
    weather: int = Field(ge=1, le=4)
    temp: float = Field(ge=-30, le=55, description="Celsius")
    humidity: float = Field(ge=0, le=100)
    windspeed: float = Field(ge=0, le=150)
    holiday: bool = False


def to_row(s: Scenario, hour: int | None = None) -> dict:
    """Derive season and working-day from the date so the inputs cannot contradict each other."""
    stamp = pd.Timestamp(s.date) + pd.Timedelta(hours=s.hour if hour is None else hour)
    return {"datetime": stamp, "season": (stamp.month - 1) // 3 + 1, "holiday": int(s.holiday),
            "workingday": int(stamp.dayofweek < 5 and not s.holiday), "weather": s.weather,
            "temp": s.temp, "humidity": s.humidity, "windspeed": s.windspeed}


@app.post("/api/predict")
def predict(s: Scenario):
    model, df, row = state["model"], state["df"], to_row(s)
    past = df[df["datetime"] == row["datetime"]]
    similar = df[(df["hour"] == s.hour) & (df["workingday"] == row["workingday"])]["count"]
    return {"prediction": round(float(model.predict([row])[0]), 1),
            "workingday": row["workingday"],
            "actual": None if past.empty else int(past["count"].iloc[0]),
            "typical": round(float(similar.mean()), 1),
            "warnings": model.warnings(row)}


class Comparison(BaseModel):
    baseline: Scenario
    scenario: Scenario


@app.post("/api/simulate")
def simulate(c: Comparison):
    """Predict all 24 hours for two days so an operator can compare them."""
    model = state["model"]
    a = model.predict([to_row(c.baseline, h) for h in range(24)])
    b = model.predict([to_row(c.scenario, h) for h in range(24)])
    warnings = list(dict.fromkeys(model.warnings(to_row(c.baseline)) + model.warnings(to_row(c.scenario))))
    return {"hours": [{"hour": h, "baseline": round(float(a[h]), 1), "scenario": round(float(b[h]), 1)}
                      for h in range(24)],
            "baseline_total": round(float(a.sum())), "scenario_total": round(float(b.sum())),
            "warnings": warnings}


@app.get("/api/model")
def model_report():
    return state["model"].report()


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@app.post("/api/ask")
def ask(q: Question):
    if not q.question.strip():
        raise HTTPException(422, "Question is empty")
    return state["assistant"].ask(q.question.strip())
