"""Dashboard aggregations. Everything the React pages show is computed here."""
import pandas as pd

from .data import SEASONS, WEATHER

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def filter_frame(df, start=None, end=None, season=None, weather=None, workingday=None):
    mask = pd.Series(True, index=df.index)
    if start:
        mask &= df["date"] >= start
    if end:
        mask &= df["date"] <= end
    for col, val in (("season", season), ("weather", weather), ("workingday", workingday)):
        if val is not None:
            mask &= df[col] == val
    return df[mask]


def _mean(df, by):
    return df.groupby(by)["count"].mean().round(1)


def summary(df: pd.DataFrame) -> dict:
    if df.empty:
        return {"empty": True}
    daily = df.groupby("date")["count"].sum()
    hourly = _mean(df, "hour")
    peak_hour = int(hourly.idxmax())
    by_type = df.groupby(["hour", "workingday"])["count"].mean().round(1).unstack()
    monthly = df.groupby(["year", "month"])["count"].mean().round(1).unstack(0)
    heat = _mean(df, ["weekday", "hour"])
    temp_bin = (df["temp"] // 4 * 4).astype(int)
    hum_bin = (df["humidity"] // 10 * 10).clip(upper=90).astype(int)

    def holiday_label(r):
        return "Holiday" if r.holiday else ("Working day" if r.workingday else "Weekend")

    day_group = df.apply(holiday_label, axis=1)
    return {
        "empty": False,
        "kpis": {
            "total_rentals": int(df["count"].sum()),
            "avg_per_hour": round(float(df["count"].mean()), 1),
            "avg_per_day": round(float(daily.mean()), 1),
            "peak_hour": peak_hour, "peak_hour_avg": float(hourly.max()),
            "peak_day": daily.idxmax(), "peak_day_total": int(daily.max()),
            "first_date": df["date"].min(), "last_date": df["date"].max(),
            "days": int(df["date"].nunique()), "rows": int(len(df)),
        },
        "hourly": [{"hour": int(h),
                    "working": by_type.loc[h].get(1) if pd.notna(by_type.loc[h].get(1)) else None,
                    "nonworking": by_type.loc[h].get(0) if pd.notna(by_type.loc[h].get(0)) else None}
                   for h in by_type.index],
        "monthly": [{"month": int(m), **{f"y{y}": (float(v) if pd.notna(v) else None) for y, v in r.items()}}
                    for m, r in monthly.iterrows()],
        "weekday": [{"day": DAYS[d], "avg": float(v)} for d, v in _mean(df, "weekday").items()],
        "day_group": [{"group": g, "avg": float(v)} for g, v in df.groupby(day_group)["count"].mean().round(1).items()],
        "season": [{"season": SEASONS[s], "avg": float(v)} for s, v in _mean(df, "season").items()],
        "weather": [{"weather": WEATHER[w], "avg": float(v), "n": int((df["weather"] == w).sum())}
                    for w, v in _mean(df, "weather").items()],
        "temperature": [{"bin": f"{b} to {b + 4}", "avg": float(v), "n": int((temp_bin == b).sum())}
                        for b, v in df.groupby(temp_bin)["count"].mean().round(1).items()],
        "humidity": [{"bin": f"{b}-{b + 10 if b < 90 else 100}", "avg": float(v)}
                     for b, v in df.groupby(hum_bin)["count"].mean().round(1).items()],
        "heatmap": [{"weekday": int(d), "hour": int(h), "avg": float(v)} for (d, h), v in heat.items()],
    }


SORTABLE = ["datetime", "season", "weather", "temp", "humidity", "windspeed", "casual", "registered", "count",
            "holiday", "workingday"]


def records(df, page=1, size=15, sort="datetime", order="desc", search=""):
    if sort not in SORTABLE:
        sort = "datetime"
    view = df
    if search:
        view = df[df["datetime"].dt.strftime("%Y-%m-%d %H:%M").str.contains(search, regex=False)]
    view = view.sort_values(sort, ascending=order == "asc", kind="stable")
    rows = view.iloc[(page - 1) * size: page * size]
    out = []
    for r in rows.itertuples():
        out.append({"datetime": r.datetime.strftime("%Y-%m-%d %H:%M"), "season": SEASONS[r.season],
                    "weather": WEATHER[r.weather], "temp": r.temp, "humidity": round(float(r.humidity), 1),
                    "windspeed": r.windspeed, "holiday": int(r.holiday), "workingday": int(r.workingday),
                    "casual": int(r.casual), "registered": int(r.registered), "count": int(r.count)})
    return {"total": int(len(view)), "page": page, "size": size, "rows": out}
