"""Checks on the map data. Run from the repo root:
    python tests/test_geo.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.logic.spatial import load_districts, weather_points

gdf = load_districts()

# 594 GADM districts plus the four parts of India that GADM leaves out
assert len(gdf) == 598, len(gdf)
assert set(gdf.loc[gdf.held_by.notna(), "district"]) == {
    "Pakistan-occupied Kashmir", "Gilgit-Baltistan", "Aksai Chin", "Shaksgam Valley"}
assert not gdf[["district", "state"]].duplicated().any()

# India's full boundary: up to about 37.1° N, and Aksai Chin out to about 80.3° E
x0, y0, x1, y1 = gdf.total_bounds
assert y1 > 37 and x1 > 97, gdf.total_bounds
kashmir = gdf[gdf.state.isin(["Jammu and Kashmir", "Ladakh"])].total_bounds
assert kashmir[2] > 80 and kashmir[3] > 37, kashmir

# current names, not GADM's old ones
assert not gdf.state.isin(["Orissa", "Uttaranchal"]).any()
assert {"Leh", "Kargil"} <= set(gdf.loc[gdf.state == "Ladakh", "district"])

# every weather point lies inside its district
assert weather_points(gdf).within(gdf.geometry).all()

print("All map checks passed:", len(gdf), "areas, bounds", gdf.total_bounds.round(2))
