"""Demand models: a naive baseline and four versions of Linear Regression.

Chronological protocol (no shuffling):
  select  : train on 2011, choose the variant on Jan-Jun 2012 (validation)
  report  : train on everything before 1 Jul 2012, score on Jul-Dec 2012 (test)
  serve   : refit the chosen variant on all rows
casual and registered are never used as inputs: they add up to the target (leakage).
"""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .data import add_features

VALID_START, TEST_START = pd.Timestamp("2012-01-01"), pd.Timestamp("2012-07-01")
ORIGIN = pd.Timestamp("2011-01-01")
NUMERIC = ["temp", "temp_sq", "humidity", "windspeed", "holiday", "workingday", "trend"]


def prepare(df: pd.DataFrame, max_trend: float | None = None) -> pd.DataFrame:
    x = df.copy()
    x["weather_group"] = x["weather"].clip(upper=3)
    x["temp_sq"] = x["temp"] ** 2
    x["trend"] = (x["datetime"] - ORIGIN).dt.days / 365.25
    if max_trend is not None:  # do not extrapolate growth beyond the data
        x["trend"] = x["trend"].clip(upper=max_trend)
    x["hour_daytype"] = x["hour"].astype(str) + "_" + x["workingday"].astype(str)
    return x


class Baseline:
    """Average rentals for the same hour and day type in the training period."""

    def fit(self, x, y):
        self.table = y.groupby([x["hour"], x["workingday"]]).mean()
        self.overall = float(y.mean())
        return self

    def predict(self, x):
        keys = pd.MultiIndex.from_frame(x[["hour", "workingday"]])
        return self.table.reindex(keys).fillna(self.overall).to_numpy()


class Linear:
    def __init__(self, interaction: bool = False, transform: str = "none"):
        self.transform = transform  # none | log | sqrt
        cats = ["month", "weather_group"] + (["hour_daytype"] if interaction else ["hour", "weekday"])
        self.columns = cats + NUMERIC
        pre = ColumnTransformer([
            ("cat", OneHotEncoder(handle_unknown="ignore"), cats),
            ("num", StandardScaler(), NUMERIC),
        ])
        self.pipe = Pipeline([("prep", pre), ("reg", LinearRegression())])

    def fit(self, x, y):
        target = {"none": y, "log": np.log1p(y), "sqrt": np.sqrt(y)}[self.transform]
        self.pipe.fit(x[self.columns], target)
        return self

    def predict(self, x):
        p = self.pipe.predict(x[self.columns])
        if self.transform == "log":
            p = np.expm1(p)
        elif self.transform == "sqrt":
            p = np.clip(p, 0, None) ** 2
        return np.clip(p, 0, None)  # a rental count cannot be negative


VARIANTS = {
    "baseline": ("Naive baseline (hour x day-type average)", lambda: Baseline()),
    "linear": ("Linear Regression (required baseline)", lambda: Linear()),
    "linear_interaction": ("Linear + hour x working-day terms", lambda: Linear(interaction=True)),
    "linear_log": ("Linear + interaction, log target", lambda: Linear(interaction=True, transform="log")),
    "linear_sqrt": ("Linear + interaction, square-root target", lambda: Linear(interaction=True, transform="sqrt")),
}


def scores(y, p) -> dict:
    return {
        "mae": float(mean_absolute_error(y, p)),
        "rmse": float(np.sqrt(mean_squared_error(y, p))),
        "r2": float(r2_score(y, p)),
        "rmsle": float(np.sqrt(np.mean((np.log1p(np.clip(p, 0, None)) - np.log1p(y)) ** 2))),
    }


class DemandModel:
    def __init__(self, df: pd.DataFrame):
        x = prepare(df)
        y = x["count"]
        valid_train = x["datetime"] < VALID_START
        valid = (x["datetime"] >= VALID_START) & (x["datetime"] < TEST_START)
        train, test = x["datetime"] < TEST_START, x["datetime"] >= TEST_START

        self.metrics, fitted = {}, {}
        for key, (label, make) in VARIANTS.items():
            v = make().fit(x[valid_train], y[valid_train])
            m = make().fit(x[train], y[train])
            fitted[key] = m
            test_pred = m.predict(x[test])
            self.metrics[key] = {"label": label, 
                                 "validation": scores(y[valid], v.predict(x[valid])),
                                 "test": scores(y[test], test_pred)}
        linear_keys = [k for k in VARIANTS if k != "baseline"]
        self.selected = min(linear_keys, key=lambda k: self.metrics[k]["validation"]["rmse"])

        held = x[test].copy()
        held["actual"] = y[test]
        held["predicted"] = fitted[self.selected].predict(x[test])
        held["plain_linear"] = fitted["linear"].predict(x[test])
        self.test_predictions = held
        self.split = {"train_rows": int(train.sum()), "test_rows": int(test.sum()),
                      "train_end": str(x.loc[train, "datetime"].max()),
                      "test_start": str(x.loc[test, "datetime"].min()),
                      "test_end": str(x.loc[test, "datetime"].max())}

        self.final = VARIANTS[self.selected][1]().fit(x, y)
        self.max_trend = float(x["trend"].max())
        self.ranges = {c: (float(x[c].min()), float(x[c].max())) for c in ["temp", "humidity", "windspeed"]}
        self.data_end = x["datetime"].max()

    def predict(self, rows: list[dict]) -> np.ndarray:
        frame = add_features(pd.DataFrame(rows))
        return self.final.predict(prepare(frame, self.max_trend))

    def warnings(self, row: dict) -> list[str]:
        out = ["Model estimate from 2011-2012 data, not a live operational forecast."]
        for col, (lo, hi) in self.ranges.items():
            if not lo <= row[col] <= hi:
                out.append(f"{col} {row[col]} is outside the observed range {lo:g} to {hi:g}; treat with caution.")
        if row["datetime"] > pd.Timestamp("2012-12-31 23:00"):
            out.append("The date is after the data period: growth is held at its last observed level.")
        if row["weather"] == 4:
            out.append("Heavy rain/ice has almost no examples; it is modelled the same as light rain/snow.")
        return out

    def report(self) -> dict:
        p = self.test_predictions
        err = p["predicted"] - p["actual"]
        by_hour = p.assign(ae=err.abs(), e=err).groupby("hour")[["ae", "e", "actual", "predicted"]].mean()
        daily = p.groupby("date")[["actual", "predicted", "plain_linear"]].sum().reset_index()
        return {
            "selected": self.selected, "split": self.split, "variants": self.metrics,
            "error_by_hour": [{"hour": int(h), "mae": r.ae, "bias": r.e, "actual": r.actual,
                               "predicted": r.predicted} for h, r in by_hour.iterrows()],
            "daily": daily.round(1).to_dict("records"),
        }
