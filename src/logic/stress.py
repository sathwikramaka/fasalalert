import json

# -----------------------------
# LOAD JSON FILE
# -----------------------------
def load_thresholds(path="data/crop_thresholds.json"):
    with open(path, "r") as f:
        return json.load(f)


# -----------------------------
# CALCULATE CSS — SIGN-AWARE
#   Temperature  → extra hot days: how much more often than normal the day's
#                  maximum passed the crop's heat limit (temp_threshold)
#   Rainfall     → excess threshold vs deficit threshold
#   Humidity     → high threshold vs low threshold
# Deficit/low thresholds default to 50% of the main threshold
# if not separately defined in crop_thresholds.json
# -----------------------------
def stress_components(heat, delta_rain, delta_humidity, crop, stage, thresholds):
    """Weighted stress from each variable; CSS is their sum x 10.
    heat: {"hot": days above the limit, "usual": the same in a normal year, "days": days counted}
    (from helpers.heat_days)."""

    crop_data = thresholds[crop][stage]
    weights   = crop_data["weights"]

    # --- TEMPERATURE ---
    # The thresholds are absolute heat limits (35 °C for wheat at grain filling), so count
    # the days above the limit and score the share of days beyond a normal year's count.
    # Cold is not scored: the thresholds give no cold limits.
    temp_score = max(0.0, (heat["hot"] - heat["usual"]) / heat["days"]) if heat["days"] else 0.0

    # --- RAINFALL ---
    if delta_rain >= 0:
        # Excess rainfall / waterlogging
        rain_score = delta_rain / crop_data["rain_threshold"]
    else:
        # Drought / deficit
        deficit_thresh = crop_data.get("rain_threshold_deficit",
                                       crop_data["rain_threshold"] * 0.5)
        rain_score     = abs(delta_rain) / deficit_thresh

    # --- HUMIDITY ---
    if delta_humidity >= 0:
        # High humidity — fungal risk
        hum_score = delta_humidity / crop_data["humidity_threshold"]
    else:
        # Low humidity — dry stress
        low_thresh = crop_data.get("humidity_threshold_low",
                                   crop_data["humidity_threshold"] * 0.5)
        hum_score  = abs(delta_humidity) / low_thresh

    return {
        "temp":     weights["temp"]     * temp_score,
        "rain":     weights["rain"]     * rain_score,
        "humidity": weights["humidity"] * hum_score,
    }


def calculate_css(heat, delta_rain, delta_humidity, crop, stage, thresholds):

    # --- CSS FORMULA ---
    css = sum(stress_components(heat, delta_rain, delta_humidity,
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
    heat = {"hot": 20, "usual": 3, "days": 30}
    css1 = calculate_css(heat, -30, 10, "wheat", "grain_filling", thresholds)
    print(f"Heat + Drought stress  → CSS: {css1} | {classify_css(css1)}")

    # Test 2: Normal conditions
    css2 = calculate_css({"hot": 0, "usual": 0, "days": 30}, 1.0, -0.5, "rice", "vegetative", thresholds)
    print(f"Near-normal conditions → CSS: {css2} | {classify_css(css2)}")
