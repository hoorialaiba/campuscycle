"""Loading, checking, cleaning and feature creation for the Kaggle train.csv."""
import numpy as np
import pandas as pd

from . import config

EXPECTED = ["datetime", "season", "holiday", "workingday", "weather", "temp", "atemp",
            "humidity", "windspeed", "casual", "registered", "count"]

# Kaggle's data page calls season 1 "spring", but in the file season 1 is January-March.
# We label by the months that are actually in the data.
SEASONS = {1: "Jan-Mar", 2: "Apr-Jun", 3: "Jul-Sep", 4: "Oct-Dec"}
WEATHER = {1: "Clear / partly cloudy", 2: "Mist / cloudy", 3: "Light rain / snow", 4: "Heavy rain / ice"}


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Return a cleaned copy and a log of every decision."""
    missing = [c for c in EXPECTED if c not in raw.columns]
    if missing:
        raise ValueError(f"train.csv is missing columns: {missing}")
    df, log = raw[EXPECTED].copy(), [f"Loaded {len(raw):,} rows and {raw.shape[1]} columns."]

    df["datetime"] = pd.to_datetime(df["datetime"], errors="coerce")
    bad = df.isna().any(axis=1)
    log.append(f"Missing or unparseable values: {int(bad.sum())} rows dropped.")
    df = df[~bad]

    dups = df.duplicated("datetime")
    log.append(f"Duplicate timestamps: {int(dups.sum())} rows dropped.")
    df = df[~dups].sort_values("datetime").reset_index(drop=True)

    invalid = (
        (df[["casual", "registered", "count"]] < 0).any(axis=1)
        | (df["casual"] + df["registered"] != df["count"])
        | ~df["weather"].isin(WEATHER) | ~df["season"].isin(SEASONS)
        | ~df["humidity"].between(0, 100) | (df["windspeed"] < 0)
    )
    log.append(f"Invalid records (negative counts, casual+registered != count, bad codes): {int(invalid.sum())} dropped.")
    df = df[~invalid].reset_index(drop=True)

    zero_h = df["humidity"] == 0
    if zero_h.any():
        days = df.loc[zero_h, "datetime"].dt.date.nunique()
        df["humidity"] = df["humidity"].astype(float)
        df.loc[zero_h, "humidity"] = np.nan
        # Fill from the neighbouring hours (time-ordered interpolation).
        df["humidity"] = df["humidity"].interpolate(limit_direction="both")
        log.append(f"Humidity of 0% is physically implausible: {int(zero_h.sum())} rows on {days} day(s) "
                   "treated as sensor faults and interpolated from neighbouring hours.")

    log.append(f"Zero wind speed: {int((df['windspeed'] == 0).sum()):,} rows kept (may be calm air or "
               "below the sensor threshold; the file cannot tell which).")
    log.append(f"Weather code 4: {int((df['weather'] == 4).sum())} row(s); merged into code 3 for modelling only.")

    days = pd.date_range(df["datetime"].min(), df["datetime"].max(), freq="h")
    gaps = days[days.day <= 19].difference(df["datetime"])
    log.append(f"Hours absent within days 1-19: {len(gaps)}. Not filled, because a missing row is not proof of zero rentals.")
    log.append("Days 20 to month end are not in train.csv (Kaggle keeps them for test.csv).")
    return df, log


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    dt = out["datetime"].dt
    out["year"], out["month"], out["hour"], out["weekday"] = dt.year, dt.month, dt.hour, dt.dayofweek
    out["date"] = dt.strftime("%Y-%m-%d")
    out["is_weekend"] = (out["weekday"] >= 5).astype(int)
    return out


def load() -> tuple[pd.DataFrame, list[str]]:
    if not config.DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found at {config.DATA_PATH}. Download train.csv from the Kaggle "
            "'Bike Sharing Demand' competition and put it in data/raw/.")
    df, log = clean(pd.read_csv(config.DATA_PATH))
    return add_features(df), log
