import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pandas as pd
import requests

# NASA POWER: daily weather and its long-term climatology from the same source
# (MERRA-2 / GEOS), so the last 30 days are compared like for like. No API key.
DAILY  = "https://power.larc.nasa.gov/api/temporal/daily/point"
CLIM   = "https://power.larc.nasa.gov/api/temporal/climatology/point"
PARAMS = "T2M,T2M_MAX,PRECTOTCORR,RH2M"  # mean and maximum temperature (°C), rain (mm/day), relative humidity (%)
NORMAL = (date(2001, 1, 1), date(2025, 12, 31))  # the years of the climatology
DAYS   = 30   # trailing window, about one month
LAG    = 14   # POWER daily runs a few days behind; ask for this many days more
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def _power(url, lat, lon, parameters=PARAMS, **extra):
    params = {"parameters": parameters, "community": "AG", "format": "JSON",
              "latitude": round(lat, 4), "longitude": round(lon, 4), **extra}
    for wait in (10, 30, 60, 120, 300, None):
        r = requests.get(url, params=params, timeout=120)
        if r.ok or wait is None or r.status_code not in (429, 500, 502, 503, 504):
            r.raise_for_status()
            return r.json()["properties"]["parameter"]
        print(f"POWER answered {r.status_code}, waiting {wait} s...")
        time.sleep(wait)


def _daily(lat, lon, start, end, parameters=PARAMS):
    p = _power(DAILY, lat, lon, parameters, start=f"{start:%Y%m%d}", end=f"{end:%Y%m%d}")
    df = pd.DataFrame(p).replace(-999.0, float("nan"))
    df.index = pd.to_datetime(df.index)
    return df


def get_weather_batch(district_df, days=DAYS):
    """Weather over the last `days` days POWER has for each row of district_df
    (columns district, lat, lon, plus any others, which are passed through):
    mean temperature (°C), total rainfall (mm), mean relative humidity (%), and each
    day's maximum temperature (°C) and average humidity (%) for counting hot and humid days."""
    end = date.today() - timedelta(days=1)
    start = end - timedelta(days=days + LAG - 1)
    with ThreadPoolExecutor(4) as pool:  # POWER asks for few parallel requests
        series = list(pool.map(lambda r: _daily(r.lat, r.lon, start, end), district_df.itertuples()))

    # One window for every place: it ends on the last day all of them have data for
    last = min(s.dropna().index.max() for s in series if s.notna().all(axis=1).any())
    window = pd.date_range(last - pd.Timedelta(days=days - 1), last)
    rows = []
    for (_, row), s in zip(district_df.iterrows(), series):
        s = s.reindex(window)
        if s.isna().all().any():
            print(f"No weather data for {row['district']}")
            continue
        rows.append({
            **{k: row[k] for k in district_df.columns if k not in ("lat", "lon")},
            "temperature": round(s["T2M"].mean(), 2),
            "humidity":    round(s["RH2M"].mean(), 1),
            # mean x days, so a missing day does not read as a dry one
            "rainfall":    round(s["PRECTOTCORR"].mean() * days, 1),
            "tmax":        s["T2M_MAX"].round(1).tolist(),
            "rh":          s["RH2M"].round(1).tolist(),
            "start": window[0].date(),
            "end":   window[-1].date(),
        })
    return pd.DataFrame(rows)


def get_normals(lat, lon, limits=(), humid_limits=()):
    """POWER's monthly climatology (2001–2025) at one point: mean temperature (°C),
    rain (mm/day) and relative humidity (%) for each month, and the share of the
    month's days whose maximum temperature passed each heat limit, and whose average
    humidity passed each humidity limit."""
    p = _power(CLIM, lat, lon, "T2M,PRECTOTCORR,RH2M")
    n = pd.DataFrame({
        "month":        range(1, 13),
        "temp_c":       [p["T2M"][m] for m in MONTHS],
        "rain_mm_day":  [p["PRECTOTCORR"][m] for m in MONTHS],
        "humidity_pct": [p["RH2M"][m] for m in MONTHS],
    })
    if limits or humid_limits:
        daily = _daily(lat, lon, *NORMAL, "T2M_MAX,RH2M")
        for var, col, lims in (("tmax", "T2M_MAX", limits), ("rh", "RH2M", humid_limits)):
            x = daily[col].dropna()
            for limit in lims:
                n[f"{var}_above_{limit}"] = (x > limit).groupby(x.index.month).mean().reindex(n.month).values
    return n
