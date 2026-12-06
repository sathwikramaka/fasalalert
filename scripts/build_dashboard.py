"""Build the dashboard data: fetch 30 days of weather for every district, score
each crop at its current growth stage, and write docs/assets/data.js plus a CSV.

    python scripts/build_dashboard.py     (about 5 minutes, most of it waiting on NASA POWER)
"""
import json
import os
import sys

import geopandas as gpd
import pandas as pd
import shapely

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from src.logic.spatial import BASE, load_districts, weather_points
from src.logic.stress import load_thresholds, stress_components, calculate_css, classify_css
from src.utils.helpers import get_anomalies, generate_advisory, normals_for_window, crop_stage, days_over
from src.utils.weather_api import get_weather_batch

OUT = "docs/assets"
CROPS = ["wheat", "rice", "maize", "cotton", "soybean", "sugarcane"]

gdf = load_districts()
gdf["id"] = range(len(gdf))
normals = pd.read_csv("data/normals_nasa_power.csv")
thresholds = load_thresholds()
calendar = {(v["district"], v["state"]): v["crops"]
            for v in json.load(open("data/crop_calendar.json", encoding="utf-8")).values() if isinstance(v, dict)}

# 1. Weather at each district's weather point, the same point the Streamlit app uses
pts = weather_points(gdf)
places = pd.DataFrame({"id": gdf["id"], "district": gdf["district"], "state": gdf["state"],
                       "gadm": gdf["NAME_2"], "held_by": gdf["held_by"], "lat": pts.y, "lon": pts.x})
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
    scored = {}
    for crop, season in calendar.get((w.gadm, w.state), {}).items():
        stage = crop_stage(season["sowing"], season["harvest"], month)
        if crop not in thresholds or stage is None:
            continue
        lim = thresholds[crop][stage]
        heat = days_over(w.tmax, normals, w.district, w.state, days, "tmax", lim["temp_threshold"])
        humid = days_over(w.rh, normals, w.district, w.state, days, "rh", lim["humidity_threshold"])
        args = (heat, a["delta_rain"], humid, crop, stage, thresholds)
        css, parts = calculate_css(*args), stress_components(*args)
        scored[crop] = {
            "stage": stage, "css": css, "cls": classify_css(css),
            "driver": max(parts, key=parts.get) if css else None,  # a zero score has no cause
            # days over the limit, the same in a normal year, the limit
            "hot": [heat["over"], round(heat["usual"]), heat["limit"]],
            "humid": [humid["over"], round(humid["usual"]), humid["limit"]],
            "advice": generate_advisory(css, crop.capitalize(), a, parts, heat, humid).split(": ", 1)[1],
        }
        rows.append({"district": w.district, "state": w.state, "crop": crop, "stage": stage,
                     "temp_c": w.temperature, "normal_temp_c": round(n[0], 1),
                     "heat_limit_c": heat["limit"], "hot_days": heat["over"], "normal_hot_days": round(heat["usual"], 1),
                     "rain_mm": w.rainfall, "normal_rain_mm": round(n[1], 1),
                     "humidity_pct": w.humidity, "normal_humidity_pct": round(n[2], 1),
                     "humid_limit_pct": humid["limit"], "humid_days": humid["over"], "normal_humid_days": round(humid["usual"], 1),
                     "css": css, "category": classify_css(css), "advisory": scored[crop]["advice"]})
    districts.append({
        "id": int(w.id), "name": w.district, "state": w.state,
        "obs": [w.temperature, w.rainfall, w.humidity],
        "norm": [round(n[0], 1), round(n[1], 1), round(n[2], 1)],
        "crops": scored,
        **({"held_by": w.held_by} if isinstance(w.held_by, str) else {}),
    })


# 3. Light outlines: simplify shared edges together so neighbours still meet
def rounded(gs):  # GeoJSON with 3 decimals, about 100 m
    def rnd(c):
        return [round(c[0], 3), round(c[1], 3)] if isinstance(c[0], float) else [rnd(x) for x in c]
    out = json.loads(gs.to_json(drop_id=True))
    for f in out["features"]:
        f["geometry"]["coordinates"] = rnd(f["geometry"]["coordinates"])
    return out


geo = gdf[["id", "state", "geometry"]].copy()
try:
    geo["geometry"] = geo.geometry.simplify_coverage(0.01)
except Exception as e:  # not a clean coverage: fall back to per-polygon simplify
    print("simplify_coverage failed, using simplify:", e)
    geo["geometry"] = geo.geometry.simplify(0.01, preserve_topology=True)
assert not geo.geometry.is_empty.any(), "a district vanished when simplified"
states = geo.dissolve(by="state")
# India's boundary: outer rings only, so gaps between GADM districts are not drawn as border;
# parts under about 1 km² are slivers, not islands
parts = [shapely.Polygon(p.exterior) for p in shapely.get_parts(states.geometry.union_all())]
outline = gpd.GeoDataFrame(geometry=[shapely.union_all([p for p in parts if p.area > 1e-4]).boundary], crs=4326)
labels = [{"name": s, "at": [round(p.y, 2), round(p.x, 2)]}
          for s, p in zip(states.index, states.geometry.representative_point())]
base = gpd.read_file(BASE)

# 4. Write
os.makedirs(OUT, exist_ok=True)
data = {
    "start": start.isoformat(), "end": end.isoformat(), "month": month,
    "crops": CROPS, "districts": districts, "states": labels,
    "weights": {c: {s: v["weights"] for s, v in thresholds[c].items()} for c in CROPS},
}
with open(f"{OUT}/data.js", "w", encoding="utf-8") as f:
    f.write("window.FA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    for name, gs in (("FA_GEO", geo[["id", "geometry"]]), ("FA_OUTLINE", outline), ("FA_BASE", base)):
        f.write(f"window.{name} = " + json.dumps(rounded(gs), ensure_ascii=False, separators=(",", ":")) + ";\n")
df = pd.DataFrame(rows)
df.to_csv(f"{OUT}/fasalalert_snapshot.csv", index=False)

gaps = pd.Series({d["name"]: d["obs"][0] - d["norm"][0] for d in districts})
print(f"Weather {start} to {end}: {len(weather)} of {len(gdf)} districts, {len(df)} crop scores")
print("Temperature against normal, °C:", gaps.describe().round(2).to_dict())
print("Furthest from normal:", gaps.abs().sort_values().tail(8).round(1).to_dict())
print(df.groupby(["crop", "category"]).size().unstack(fill_value=0))
print("Main cause:", pd.Series([s["driver"] for d in districts for s in d["crops"].values()]).value_counts().to_dict())
print(f"data.js {os.path.getsize(f'{OUT}/data.js') / 1e6:.1f} MB")
