"""Climate normals for every district from NASA POWER, taken at the same point as the
daily weather: the monthly climatology, and how often the day's maximum temperature
passed each crop heat limit in data/crop_thresholds.json, and how often the daily
average humidity passed each humidity limit, 2001–2025. Run again when the limits
change (about 10 minutes); writes data/normals_nasa_power.csv.

    python scripts/make_normals.py
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
os.chdir(ROOT)
from src.logic.spatial import load_districts, weather_points
from src.logic.stress import load_thresholds
from src.utils.weather_api import get_normals

gdf = load_districts()
pts = weather_points(gdf)
stages = [s for name, crop in load_thresholds().items() if not name.startswith("_") for s in crop.values()]
limits = sorted({s["temp_threshold"] for s in stages})
humid_limits = sorted({s["humidity_threshold"] for s in stages})


def one(i):
    n = get_normals(pts.iloc[i].y, pts.iloc[i].x, limits, humid_limits)
    n.insert(0, "state", gdf["state"].iloc[i])
    n.insert(0, "district", gdf["district"].iloc[i])
    return n


with ThreadPoolExecutor(2) as pool:  # 25 years of daily data per point: go gently
    normals = pd.concat(pool.map(one, range(len(gdf))), ignore_index=True)
normals.round(3).to_csv("data/normals_nasa_power.csv", index=False)
print(len(normals) // 12, "districts written")
