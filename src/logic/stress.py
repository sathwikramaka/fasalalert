import json

# -----------------------------
# LOAD JSON FILE
# -----------------------------
def load_thresholds(path="data/crop_thresholds.json"):
    with open(path, "r") as f:
        return json.load(f)


# -----------------------------
# CALCULATE CSS
#   Temperature  → extra hot days: how much more often than a normal year the
#                  day's maximum passed the crop's heat limit (temp_threshold)
#   Rainfall     → sign-aware: excess threshold vs deficit threshold
#                  (deficit defaults to 50% of the threshold if not defined);
#                  a deficit at harvest is not stress
#   Humidity     → extra humid days: the same, for the day's average humidity
#                  and the crop's humidity limit (humidity_threshold)
# -----------------------------
def _extra(c):
    """Share of the days over the limit beyond a normal year's count (0 if fewer)."""
    return max(0.0, (c["over"] - c["usual"]) / c["days"]) if c["days"] else 0.0


def stress_components(heat, delta_rain, humid, crop, stage, thresholds):
    """Weighted stress from each variable; CSS is their sum x 10.
    heat, humid: {"over": days over the limit, "usual": the same in a normal year,
    "days": days counted}, from helpers.days_over."""

    crop_data = thresholds[crop][stage]
    weights   = crop_data["weights"]

    # The temperature and humidity thresholds are absolute limits (35 °C and 75 % for
    # wheat at grain filling), so count the days over them. Cold and dry air are not
    # scored: the thresholds give no lower limits.
    temp_score = _extra(heat)
    hum_score  = _extra(humid)

    # --- RAINFALL ---
    if delta_rain >= 0:
        # Excess rainfall / waterlogging
        rain_score = delta_rain / crop_data["rain_threshold"]
    elif stage == "harvest":
        # At harvest rain is the harm (lodging, shattering, mould, sucrose loss:
        # every crop's harvest note), not a dry month
        rain_score = 0.0
    else:
        # Drought / deficit
        deficit_thresh = crop_data.get("rain_threshold_deficit",
                                       crop_data["rain_threshold"] * 0.5)
        rain_score     = abs(delta_rain) / deficit_thresh

    return {
        "temp":     weights["temp"]     * temp_score,
        "rain":     weights["rain"]     * rain_score,
        "humidity": weights["humidity"] * hum_score,
    }


def calculate_css(heat, delta_rain, humid, crop, stage, thresholds):

    # --- CSS FORMULA ---
    css = sum(stress_components(heat, delta_rain, humid,
                                crop, stage, thresholds).values()) * 10

    # Clamp to valid 0–10 range
    return round(max(0.0, min(10.0, css)), 2)


# -----------------------------
# CLASSIFY CSS
# -----------------------------
def classify_css(css):
    if css < 3:
        return "Low"
    elif css < 6:
        return "Moderate"
    else:
        return "High"


# -----------------------------
# TEST RUN
# -----------------------------
if __name__ == "__main__":

    thresholds = load_thresholds()

    # Test 1: Heat + drought: 20 of 30 days above 35 °C against 3 normally
    heat = {"over": 20, "usual": 3, "days": 30}
    humid = {"over": 0, "usual": 0, "days": 30}
    css1 = calculate_css(heat, -30, humid, "wheat", "grain_filling", thresholds)
    print(f"Heat + Drought stress  → CSS: {css1} | {classify_css(css1)}")

    # Test 2: Normal conditions
    css2 = calculate_css(humid, 1.0, humid, "rice", "vegetative", thresholds)
    print(f"Near-normal conditions → CSS: {css2} | {classify_css(css2)}")
