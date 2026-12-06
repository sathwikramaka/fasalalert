import time
from datetime import date, timedelta

import pandas as pd
import requests

# Open-Meteo: free for non-commercial use, no API key.
URL = "https://api.open-meteo.com/v1/forecast"
DAYS = 30    # trailing window, about one month, to match the monthly IMD normals
BATCH = 100  # locations per request


def get_weather_batch(district_df, days=DAYS):
    """Weather over the last `days` complete days for each row of district_df
    (columns district, lat, lon, plus any others, which are passed through):
    mean temperature (°C), total rainfall (mm) and mean relative humidity (%)."""
    end = date.today() - timedelta(days=1)
    start = end - timedelta(days=days - 1)
    rows = []
    for i in range(0, len(district_df), BATCH):
        part = district_df.iloc[i:i + BATCH]
        params = {
            "latitude":  ",".join(f"{v:.4f}" for v in part["lat"]),
            "longitude": ",".join(f"{v:.4f}" for v in part["lon"]),
            "daily": "temperature_2m_mean,relative_humidity_2m_mean,precipitation_sum",
            "timezone": "Asia/Kolkata",
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        }
        for _ in range(3):
            response = requests.get(URL, params=params, timeout=60)
            if response.status_code != 429:
                break
            print("Rate limit hit, waiting 60 seconds...")
            time.sleep(60)
        response.raise_for_status()
        data = response.json()
        if isinstance(data, dict):  # a single location comes back as one object
            data = [data]

        for (_, row), loc in zip(part.iterrows(), data):
            d = pd.DataFrame(loc["daily"])
            if d["temperature_2m_mean"].isna().all():
                print(f"No weather data for {row['district']}")
                continue
            rows.append({
                **{k: row[k] for k in part.columns if k not in ("lat", "lon")},
                "temperature": round(d["temperature_2m_mean"].mean(), 2),
                "humidity":    round(d["relative_humidity_2m_mean"].mean(), 1),
                # mean x days, so a missing day does not read as a dry one
                "rainfall":    round(d["precipitation_sum"].mean() * days, 1),
                "start": start,
                "end":   end,
            })
        if i + BATCH < len(district_df):
            time.sleep(30)  # each location costs about two calls; stay under 600 a minute
    return pd.DataFrame(rows)
