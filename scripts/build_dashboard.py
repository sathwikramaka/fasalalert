"""Build the dashboard data: fetch 30 days of weather for every district, score
each crop at its current growth stage, and write docs/assets/data.js plus a CSV.

    python scripts/build_dashboard.py     (about 3 minutes, most of it waiting on the weather API)
"""
import json
import os
import sys

import geopandas as gpd
import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from src.logic.stress import load_thresholds, stress_components, calculate_css, classify_css
from src.utils.helpers import get_anomalies, generate_advisory, normals_for_window, crop_stage
from src.utils.weather_api import get_weather_batch

OUT = "docs/assets"
CROPS = ["wheat", "rice", "maize", "cotton", "soybean", "sugarcane"]
# A 30-day mean this far from the normal means the normal does not fit the place: the
# normals file shares one profile across most of a state, so hill districts get plains
# values and the reverse (Uttarkashi -26 °C, Jammu +9 °C). Those districts are not scored.
MAX_TEMP_GAP = 6

gdf = gpd.read_file("data/india_districts.geojson").to_crs(4326)
gdf["id"] = range(len(gdf))
normals = pd.read_csv("data/imd_district_normals.csv")
thresholds = load_thresholds()
calendar = [v for v in json.load(open("data/crop_calendar.json", encoding="utf-8")).values() if isinstance(v, dict)]


def crops_grown(district, state):
    hits = [v for v in calendar if v["district"].lower() == district.lower()]
    if len(hits) > 1:  # name shared by two states
        hits = [v for v in hits if v["state"] == state]
    return hits[0]["crops"] if hits else {}


# 1. Weather at each district's centroid, the same point the Streamlit app uses
pts = gdf.geometry.centroid
places = pd.DataFrame({"id": gdf["id"], "district": gdf["NAME_2"], "state": gdf["NAME_1"], "lat": pts.y, "lon": pts.x})
weather = get_weather_batch(places)
start, end = weather["start"].iloc[0], weather["end"].iloc[0]
days = pd.date_range(start, end)
month = end.month

# 2. Score every crop the calendar lists for the district, at this month's stage
districts, rows = [], []
for w in weather.itertuples():
    n = normals_for_window(normals, w.district, w.state, days)
    if n is None:
        continue
    a = get_anomalies(w.temperature, w.rainfall, w.humidity, *n)
    deltas = (a["delta_temp"], a["delta_rain"], a["delta_humidity"])
    fits = abs(a["delta_temp"]) <= MAX_TEMP_GAP
    scored = {}
    for crop, season in crops_grown(w.district, w.state).items() if fits else ():
        stage = crop_stage(season["sowing"], season["harvest"], month)
        if crop not in thresholds or stage is None:
            continue
        css = calculate_css(*deltas, crop, stage, thresholds)
        parts = stress_components(*deltas, crop, stage, thresholds)
        scored[crop] = {
            "stage": stage, "css": css, "cls": classify_css(css),
            "driver": max(parts, key=parts.get),
            "advice": generate_advisory(css, crop.capitalize(), a, parts).split(": ", 1)[1],
        }
        rows.append({"district": w.district, "state": w.state, "crop": crop, "stage": stage,
                     "temp_c": w.temperature, "normal_temp_c": round(n[0], 1),
                     "rain_mm": w.rainfall, "normal_rain_mm": round(n[1], 1),
                     "humidity_pct": w.humidity, "normal_humidity_pct": round(n[2], 1),
                     "css": css, "category": classify_css(css), "advisory": scored[crop]["advice"]})
    districts.append({
        "id": int(w.id), "name": w.district, "state": w.state,
        "obs": [w.temperature, w.rainfall, w.humidity],
        "norm": [round(n[0], 1), round(n[1], 1), round(n[2], 1)],
        "crops": scored,
        **({} if fits else {"fit": False}),
    })

# 3. Light district outlines: simplify shared edges together so neighbours still meet
geo = gdf[["id", "geometry"]].copy()
try:
    geo["geometry"] = geo.geometry.simplify_coverage(0.01)
except Exception as e:  # not a clean coverage: fall back to per-polygon simplify
    print("simplify_coverage failed, using simplify:", e)
    geo["geometry"] = geo.geometry.simplify(0.01, preserve_topology=True)
assert not geo.geometry.is_empty.any(), "a district vanished when simplified"
geojson = json.loads(geo.to_json(drop_id=True))
for f in geojson["features"]:  # 3 decimals, about 100 m
    def rnd(c):
        return [round(c[0], 3), round(c[1], 3)] if isinstance(c[0], float) else [rnd(x) for x in c]
    f["geometry"]["coordinates"] = rnd(f["geometry"]["coordinates"])

# 4. Write
os.makedirs(OUT, exist_ok=True)
data = {
    "start": start.isoformat(), "end": end.isoformat(), "month": month,
    "crops": CROPS, "districts": districts,
    "weights": {c: {s: v["weights"] for s, v in thresholds[c].items()} for c in CROPS},
}
with open(f"{OUT}/data.js", "w", encoding="utf-8") as f:
    f.write("window.FA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    f.write("window.FA_GEO = " + json.dumps(geojson, separators=(",", ":")) + ";\n")
pd.DataFrame(rows).to_csv(f"{OUT}/fasalalert_snapshot.csv", index=False)

df = pd.DataFrame(rows)
print(f"Weather {start} to {end}: {len(weather)} of {len(gdf)} districts, {len(df)} crop scores")
print("Not scored, normal does not fit:", ", ".join(f"{d['name']} ({d['state']}, {d['obs'][0] - d['norm'][0]:+.1f} °C)" for d in districts if "fit" in d))
print(df.groupby(["crop", "category"]).size().unstack(fill_value=0))
print(f"data.js {os.path.getsize(f'{OUT}/data.js') / 1e6:.1f} MB")
