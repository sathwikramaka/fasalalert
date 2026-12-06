"""End-to-end check of the scoring pipeline, offline. Run from the repo root:
    python tests/test_pipeline.py
"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.logic.stress import load_thresholds, stress_components, calculate_css, classify_css
from src.utils.helpers import get_anomalies, generate_advisory, normals_for_window, crop_stage, days_over

thresholds = load_thresholds()
normals = pd.read_csv("data/normals_nasa_power.csv")

# 1. Sample run: wheat at grain filling, 12 of 30 days above 35 °C against 3 normally,
#    and 8 days averaging above 75 % humidity against 2
anomalies = get_anomalies(36, 70, 80, 28, 50, 65)
heat = {"over": 12, "usual": 3, "days": 30, "limit": 35}
humid = {"over": 8, "usual": 2, "days": 30, "limit": 75}
css = calculate_css(heat, anomalies["delta_rain"], humid, "wheat", "grain_filling", thresholds)
parts = stress_components(heat, anomalies["delta_rain"], humid, "wheat", "grain_filling", thresholds)
assert anomalies == {"delta_temp": 8, "delta_rain": 20, "delta_humidity": 15}
assert css == round(sum(parts.values()) * 10, 2) == 2.7, css  # (0.6*9/30 + 0.2*20/80 + 0.2*6/30) * 10
assert classify_css(css) == "Low" and classify_css(4) == "Moderate" and classify_css(6) == "High"
# fewer hot or humid days than normal scores nothing: cold and dry air are not scored
fewer = {"over": 1, "usual": 5, "days": 30}
assert stress_components(fewer, 0, fewer, "wheat", "grain_filling", thresholds) == {"temp": 0, "rain": 0, "humidity": 0}

# 2. Sign-aware rain: a deficit uses the half-size threshold, so it scores twice an equal excess
none = {"over": 0, "usual": 0, "days": 30}
wet = calculate_css(none, 20, none, "rice", "vegetative", thresholds)
dry = calculate_css(none, -20, none, "rice", "vegetative", thresholds)
assert abs(dry - 2 * wet) < 0.02, (wet, dry)
#    At harvest rain is the harm, not a dry month: a deficit scores nothing there,
#    an excess still does, and a deficit at sowing still does
assert stress_components(none, -40, none, "sugarcane", "harvest", thresholds)["rain"] == 0
assert stress_components(none, 40, none, "sugarcane", "harvest", thresholds)["rain"] > 0
assert stress_components(none, -40, none, "sugarcane", "sowing", thresholds)["rain"] > 0
dry_harvest = get_anomalies(25, 100, 70, 25, 200, 70)
parts = stress_components(none, dry_harvest["delta_rain"], none, "sugarcane", "harvest", thresholds)
assert "irrigation" not in generate_advisory(4, "Sugarcane", dry_harvest, parts, none, none)

# 3. Advisory names the variable that drives the score: a heatwave (20 hot days
#    against 2) outweighs a 30 mm rain deficit for wheat at grain filling
a = get_anomalies(38, 20, 60, 29, 50, 60)
heat = {"over": 20, "usual": 2, "days": 30, "limit": 35}
parts = stress_components(heat, a["delta_rain"], none, "wheat", "grain_filling", thresholds)
assert parts["temp"] > parts["rain"]
assert "Wheat: High heat stress (20 of 30 days above 35 °C, against 2 in a normal year)" in generate_advisory(7, "Wheat", a, parts, heat, none)
#    and a humid month (25 humid days against 5) with no other stress names humidity
humid = {"over": 25, "usual": 5, "days": 30, "limit": 85}
parts = stress_components(none, 0, humid, "soybean", "flowering", thresholds)
assert max(parts, key=parts.get) == "humidity"
assert "25 of 30 days averaging above 85 % humidity, against 5 in a normal year" in generate_advisory(7, "Soybean", a, parts, none, humid)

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

# 5. Days over a limit: missing days are skipped, not counted as under the limit, and
#    the normal count comes from the same months' share of such days in 2001–2025
nan = float("nan")
march = pd.date_range("2026-03-01", "2026-03-04")
row = normals[(normals.district == "Delhi") & (normals.month == 3)].iloc[0]
h = days_over([36, 34, nan, 37], normals, "Delhi", "Delhi", march, "tmax", 35)
assert (h["over"], h["days"]) == (2, 3) and abs(h["usual"] - 3 * row["tmax_above_35"]) < 1e-9, h
h = days_over([80, nan, 70, 76], normals, "Delhi", "Delhi", march, "rh", 75)
assert (h["over"], h["days"]) == (2, 3) and abs(h["usual"] - 3 * row["rh_above_75"]) < 1e-9, h
stages = [s for k, c in thresholds.items() if not k.startswith("_") for s in c.values()]
assert all(f"tmax_above_{s['temp_threshold']}" in normals for s in stages)  # every limit has its normal
assert all(f"rh_above_{s['humidity_threshold']}" in normals for s in stages)

# 6. Growth stage from the crop calendar
assert crop_stage("November", "March – April", 12) == "vegetative"
assert crop_stage("November", "March – April", 3) == "grain_filling"
assert crop_stage("November", "March – April", 7) is None  # not in the field
assert crop_stage("June", "October – November", 6) == "sowing"
assert crop_stage("June", "October – November", 11) == "harvest"
assert crop_stage("February – March", "January – February", 12) == "grain_filling"  # year-round cane

print("All pipeline checks passed. Sample CSS:", css, classify_css(css))
