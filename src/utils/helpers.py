import calendar
import re

# -----------------------------
# ANOMALY CALCULATION
# -----------------------------
def calculate_anomaly(current, normal):
    return current - normal


# -----------------------------
# FULL ANOMALY FUNCTION
# Returns delta for all three variables
# -----------------------------
def get_anomalies(temp, rain, humidity, normal_temp, normal_rain, normal_humidity):

    return {
        "delta_temp":     calculate_anomaly(temp,     normal_temp),
        "delta_rain":     calculate_anomaly(rain,     normal_rain),
        "delta_humidity": calculate_anomaly(humidity, normal_humidity)
    }


# -----------------------------
# NORMALS FOR THE SAME DAYS AS THE OBSERVED WINDOW
# (data/normals_nasa_power.csv: monthly means at each district's weather point)
# Temperature and humidity: mean of each day's monthly normal.
# Rainfall: each day's normal mm/day, summed over the window.
# -----------------------------
def normals_for_window(normals_df, district, state, days):
    # match the state too: Aurangabad, Bilaspur, Hamirpur, Raigarh are in two states
    rows = normals_df[(normals_df["district"] == district) & (normals_df["state"] == state)]
    if rows.empty:
        return None
    m = rows.set_index("month").loc[[d.month for d in days]]
    return m["temp_c"].mean(), m["rain_mm_day"].sum(), m["humidity_pct"].mean()


# -----------------------------
# DAYS OVER A LIMIT: days whose value passed the crop's limit (var "tmax":
# maximum temperature; "rh": average humidity), against the same days in a
# normal year (2001–2025 share for each month, column {var}_above_{limit}).
# Missing days are skipped, not counted as days under the limit.
# -----------------------------
def days_over(values, normals_df, district, state, days, var, limit):
    v = [x for x in values if x == x]
    rows = normals_df[(normals_df["district"] == district) & (normals_df["state"] == state)]
    share = rows.set_index("month").loc[[d.month for d in days], f"{var}_above_{limit}"].mean()
    return {"over": sum(x > limit for x in v), "usual": share * len(v), "days": len(v), "limit": limit}


# -----------------------------
# GROWTH STAGE FROM THE ICAR CROP CALENDAR
# Returns None when the crop is not in the field that month.
# -----------------------------
MONTHS = {name: i for i, name in enumerate(calendar.month_name) if name}

def crop_stage(sowing, harvest, month):
    sow  = MONTHS[re.findall(r"[A-Z][a-z]+", sowing)[0]]    # "May – June" -> May
    harv = MONTHS[re.findall(r"[A-Z][a-z]+", harvest)[-1]]  # "March – April" -> April
    length = (harv - sow) % 12 or 12
    p = (month - sow) % 12
    if p > length:
        return None
    if p == 0:
        return "sowing"
    if p == length:
        return "harvest"
    f = p / length
    return "vegetative" if f <= 0.5 else "flowering" if f < 0.8 else "grain_filling"


def _over(c, what):
    return f"{c['over']} of {c['days']} days {what}, against {c['usual']:.0f} in a normal year"


def _hot(heat):
    return _over(heat, f"above {heat['limit']} °C")


def _humid(humid):
    return _over(humid, f"averaging above {humid['limit']} % humidity")


# -----------------------------
# DIRECTION-AWARE ADVISORY GENERATOR
#   more hot days than normal   → heat stress
#   ΔRain < 0  → drought         | ΔRain > 0  → waterlogging
#   more humid days than normal → fungal risk
# -----------------------------
# components (from stress.stress_components) picks the dominant driver by its
# share of the score; heat and humid are the dicts from days_over.
def generate_advisory(css, crop, anomalies=None, components=None, heat=None, humid=None):

    if css < 3:
        return f"{crop}: No stress. Conditions are normal."

    elif css < 6:
        if anomalies:
            dr = anomalies["delta_rain"]
            hints = []
            if heat and heat["over"] >= heat["usual"] + 3:
                hints.append(f"{_hot(heat)} — monitor for heat stress")
            if dr < -10 and (not components or components["rain"] > 0):  # not at harvest
                hints.append("rainfall deficit — consider supplemental irrigation")
            elif dr > 10:
                hints.append("excess rainfall — check field drainage")
            if humid and humid["over"] >= humid["usual"] + 3:
                hints.append(f"{_humid(humid)} — watch for fungal disease")
            if hints:
                h = "; ".join(hints)
                return f"{crop}: Moderate stress. {h[0].upper() + h[1:]}."
        return f"{crop}: Moderate stress. Monitor field conditions closely."

    else:
        # High stress — direction-specific urgent advisory
        if anomalies and components:
            dr = anomalies["delta_rain"]

            # The dominant driver is the largest part of the score
            dominant = max(components, key=components.get)

            if dominant == "temp":
                return (f"{crop}: HIGH heat stress ({_hot(heat)}). "
                        f"Irrigate within 48 hours to cool root zone.")

            elif dominant == "rain":
                if dr < 0:
                    return (f"{crop}: HIGH drought stress "
                            f"({-dr:.0f} mm less rain than normal). "
                            f"Irrigate immediately — crop water demand critical.")
                else:
                    return (f"{crop}: HIGH waterlogging risk "
                            f"({dr:.0f} mm more rain than normal). "
                            f"Ensure drainage channels are clear.")

            else:  # humidity dominant
                return (f"{crop}: HIGH humidity stress ({_humid(humid)}). "
                        f"Apply fungicide — disease outbreak risk.")

        return f"{crop}: HIGH stress! Take immediate action (irrigation/spray)."


# -----------------------------
# TEST RUN
# -----------------------------
if __name__ == "__main__":

    anomalies = get_anomalies(38, 5, 85, 29, 50, 68)
    heat = {"over": 18, "usual": 4, "days": 30, "limit": 35}
    humid = {"over": 12, "usual": 5, "days": 30, "limit": 75}
    parts = {"temp": 0.28, "rain": 0.1, "humidity": 0.05}
    print("Anomalies:", anomalies)

    print(generate_advisory(8.5, "Wheat", anomalies, parts, heat, humid))
    print(generate_advisory(4.2, "Rice",  anomalies, parts, heat, humid))
    print(generate_advisory(1.5, "Maize", anomalies))
