"""End-to-end check of the scoring pipeline, offline. Run from the repo root:
    python tests/test_pipeline.py
"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.logic.stress import load_thresholds, stress_components, calculate_css, classify_css
from src.utils.helpers import get_anomalies, generate_advisory, normals_for_window, crop_stage, heat_days

thresholds = load_thresholds()
normals = pd.read_csv("data/normals_nasa_power.csv")

# 1. Sample run: wheat at grain filling, 12 of 30 days above 35 °C against 3 normally
anomalies = get_anomalies(36, 70, 80, 28, 50, 65)
heat = {"hot": 12, "usual": 3, "days": 30, "limit": 35}
css = calculate_css(heat, anomalies["delta_rain"], anomalies["delta_humidity"], "wheat", "grain_filling", thresholds)
parts = stress_components(heat, anomalies["delta_rain"], anomalies["delta_humidity"], "wheat", "grain_filling", thresholds)
assert anomalies == {"delta_temp": 8, "delta_rain": 20, "delta_humidity": 15}
assert css == round(sum(parts.values()) * 10, 2) == 2.7, css  # (0.6*9/30 + 0.2*20/80 + 0.2*15/75) * 10
assert classify_css(css) == "Low" and classify_css(4) == "Moderate" and classify_css(6) == "High"
# fewer hot days than normal is no heat stress, and cold is not scored
assert stress_components({"hot": 1, "usual": 5, "days": 30}, 0, 0, "wheat", "grain_filling", thresholds)["temp"] == 0

# 2. Sign-aware: a deficit uses the half-size threshold, so it scores twice an equal excess
none = {"hot": 0, "usual": 0, "days": 30}
wet = calculate_css(none, 20, 0, "rice", "vegetative", thresholds)
dry = calculate_css(none, -20, 0, "rice", "vegetative", thresholds)
assert abs(dry - 2 * wet) < 0.02, (wet, dry)

# 3. Advisory names the variable that drives the score: a heatwave (20 hot days
#    against 2) outweighs a 30 mm rain deficit for wheat at grain filling
a = get_anomalies(38, 20, 60, 29, 50, 60)
heat = {"hot": 20, "usual": 2, "days": 30, "limit": 35}
parts = stress_components(heat, a["delta_rain"], a["delta_humidity"], "wheat", "grain_filling", thresholds)
assert parts["temp"] > parts["rain"]
assert "heat stress (20 of 30 days above 35 °C, against 2 in a normal year)" in generate_advisory(7, "Wheat", a, parts, heat)

# 4. Normals over a window: two districts share a name, and rain is mm/day summed per day
nov_dec = pd.date_range("2026-11-16", "2026-12-15")  # 15 days of each month
bihar = normals_for_window(normals, "Aurangabad", "Bihar", nov_dec)
maha = normals_for_window(normals, "Aurangabad", "Maharashtra", nov_dec)
assert bihar != maha
assert normals_for_window(normals, "Aurangabad", "Gujarat", nov_dec) is None
nov, dec = (normals[(normals.district == "Delhi") & (normals.month == m)].iloc[0] for m in (11, 12))
t, r, h = normals_for_window(normals, "Delhi", "Delhi", nov_dec)
assert abs(t - (nov.temp_c + dec.temp_c) / 2) < 1e-9
assert abs(r - (nov.rain_mm_day + dec.rain_mm_day) * 15) < 1e-9
assert len(normals) == 598 * 12 and normals[["district", "state"]].drop_duplicates().shape[0] == 598

# 5. Hot days: missing days are skipped, not counted as cool, and the normal count
#    comes from the same months' share of hot days in 2001–2025
nan = float("nan")
h = heat_days([36, 34, nan, 37], normals, "Delhi", "Delhi", pd.date_range("2026-03-01", "2026-03-04"), 35)
share = normals[(normals.district == "Delhi") & (normals.month == 3)].iloc[0]["tmax_above_35"]
assert (h["hot"], h["days"]) == (2, 3) and abs(h["usual"] - 3 * share) < 1e-9, h
limits = {s["temp_threshold"] for k, c in thresholds.items() if not k.startswith("_") for s in c.values()}
assert all(f"tmax_above_{x}" in normals for x in limits)  # every heat limit has its normal

# 6. Growth stage from the crop calendar
assert crop_stage("November", "March – April", 12) == "vegetative"
assert crop_stage("November", "March – April", 3) == "grain_filling"
assert crop_stage("November", "March – April", 7) is None  # not in the field
assert crop_stage("June", "October – November", 6) == "sowing"
assert crop_stage("June", "October – November", 11) == "harvest"
assert crop_stage("February – March", "January – February", 12) == "grain_filling"  # year-round cane

print("All pipeline checks passed. Sample CSS:", css, classify_css(css))
