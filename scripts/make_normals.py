"""Climate normals for every district from NASA POWER's monthly climatology, taken at
the same point as the daily weather. Run once (about 3 minutes); writes
data/normals_nasa_power.csv.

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
from src.utils.weather_api import get_normals

gdf = load_districts()
pts = weather_points(gdf)


def one(i):
    n = get_normals(pts.iloc[i].y, pts.iloc[i].x)
    n.insert(0, "state", gdf["state"].iloc[i])
    n.insert(0, "district", gdf["district"].iloc[i])
    return n


with ThreadPoolExecutor(4) as pool:
    normals = pd.concat(pool.map(one, range(len(gdf))), ignore_index=True)
normals.round(2).to_csv("data/normals_nasa_power.csv", index=False)
print(len(normals) // 12, "districts written")
