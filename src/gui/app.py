import streamlit as st
import pandas as pd
import sys
import os

# Run from the project root, wherever streamlit was started
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from src.utils.weather_api import get_weather_batch
from src.logic.spatial import (
    load_districts,
    get_centroid,
    join_weather_to_districts,
    build_choropleth_map
)
from src.logic.stress  import load_thresholds, stress_components, calculate_css, classify_css
from src.utils.helpers import get_anomalies, generate_advisory, normals_for_window, days_over

# ---------------------------
# PAGE SETUP
# ---------------------------
st.set_page_config(page_title="FasalAlert", layout="wide")
st.title("🌾 FasalAlert — Crop Stress & Weather Risk Advisory")
st.caption("Scores the districts you pick with the last 30 days of NASA POWER weather. "
           "For every district at once, see the [live dashboard](https://sathwikramaka.github.io/fasalalert/).")

# ---------------------------
# LOAD STATIC DATA (cached)
# ---------------------------
@st.cache_resource  # one shared copy of the 78 MB district file; only read, never changed
def load_geo():
    return load_districts()

@st.cache_data
def load_normals():
    return pd.read_csv("data/normals_nasa_power.csv")

gdf        = load_geo()
normals_df = load_normals()
thresholds = load_thresholds()
states     = sorted(gdf["state"].unique())

# ---------------------------
# SIDEBAR
# ---------------------------
st.sidebar.header("🔍 User Inputs")

selected_state = st.sidebar.selectbox("Select State", states)

districts_in_state = sorted(
    gdf[gdf["state"] == selected_state]["district"].unique()
)

selected_districts = st.sidebar.multiselect(
    "Select Districts (1–20)",
    districts_in_state,
    default=districts_in_state[:3],
    max_selections=20,
)

crop = st.sidebar.selectbox(
    "Select Crop",
    ["wheat", "rice", "maize", "cotton", "soybean", "sugarcane"],
    format_func=str.capitalize,
)

stage = st.sidebar.radio(
    "Growth Stage",
    ["sowing", "vegetative", "flowering", "grain_filling", "harvest"],
    format_func=lambda s: s.replace("_", " ").capitalize(),
)

fetch = st.sidebar.button("🚀 Fetch & Analyse")

# ---------------------------
# MAIN PIPELINE
# ---------------------------
if fetch:
    if not selected_districts:
        st.warning("Please select at least one district.")
        st.stop()

    # STEP 1 — GET COORDINATES FROM GEOJSON
    district_coords = []
    for d in selected_districts:
        lat, lon = get_centroid(d, selected_state, gdf)
        if lat is not None:
            district_coords.append({"district": d, "lat": lat, "lon": lon})

    if not district_coords:
        st.error("Could not find coordinates for selected districts. "
                 "Check district names match the GeoJSON file.")
        st.stop()

    district_df = pd.DataFrame(district_coords)

    # STEP 2 — FETCH THE LAST 30 DAYS OF WEATHER
    with st.spinner("Fetching the last 30 days of weather from NASA POWER..."):
        weather_df = get_weather_batch(district_df)

    if weather_df.empty:
        st.error("No weather data received. Check the internet connection.")
        st.stop()

    # STEP 3 — COMPUTE ANOMALIES, CSS, AND ADVISORY PER DISTRICT
    results = []
    for _, row in weather_df.iterrows():
        district = row["district"]

        # Normals for the same 30 days as the observed weather
        days    = pd.date_range(row["start"], row["end"])
        normals = normals_for_window(normals_df, district, selected_state, days)
        if normals is None:
            st.warning(f"No climate normal for {district}; left out.")
            continue
        n_temp, n_rain, n_hum = normals

        # Compute anomalies (observed minus historical normal)
        anomalies = get_anomalies(
            row["temperature"], row["rainfall"], row["humidity"],
            n_temp, n_rain, n_hum
        )

        # Hot and humid days over the crop's limits, against a normal year
        limits = thresholds[crop][stage]
        heat  = days_over(row["tmax"], normals_df, district, selected_state, days, "tmax", limits["temp_threshold"])
        humid = days_over(row["rh"], normals_df, district, selected_state, days, "rh", limits["humidity_threshold"])

        # Compute CSS: extra hot days, sign-aware rain, extra humid days
        args = (heat, anomalies["delta_rain"], humid, crop, stage, thresholds)
        css_score  = calculate_css(*args)
        components = stress_components(*args)

        category = classify_css(css_score)
        advisory = generate_advisory(css_score, crop.capitalize(), anomalies, components, heat, humid)

        results.append({
            "District":      district,
            "State":         selected_state,
            "Crop":          crop.capitalize(),
            "Stage":         stage.replace("_", " ").capitalize(),
            "Temp (°C)":     row["temperature"],  # 30-day means and rain total
            "ΔTemp":         round(anomalies["delta_temp"],     2),
            f"Days > {heat['limit']} °C": f"{heat['over']} (normal {heat['usual']:.0f})",
            "Rainfall (mm)": row["rainfall"],
            "ΔRainfall":     round(anomalies["delta_rain"],     2),
            "Humidity (%)":  row["humidity"],
            "ΔHumidity":     round(anomalies["delta_humidity"], 2),
            f"Days > {humid['limit']} %": f"{humid['over']} (normal {humid['usual']:.0f})",
            "CSS":           css_score,
            "Category":      category,
            "Advisory":      advisory
        })

    if not results:
        st.stop()
    results_df = pd.DataFrame(results)

    # ---------------------------
    # OUTPUT 1 — 4 SUMMARY METRIC CARDS
    # ---------------------------
    st.subheader("📊 Summary")
    st.caption(f"Weather for {weather_df['start'].iloc[0]:%d %b} to {weather_df['end'].iloc[0]:%d %b %Y} "
               "(NASA POWER daily values), compared with the 2001–2025 normal for the same days.")

    avg_css       = round(results_df["CSS"].mean(), 2)
    hottest       = results_df.loc[results_df["Temp (°C)"].idxmax(),    "District"]
    wettest       = results_df.loc[results_df["Rainfall (mm)"].idxmax(),"District"]
    most_stressed = results_df.loc[results_df["CSS"].idxmax(),          "District"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("🌡️ Avg Stress Score (CSS)", avg_css)
    c2.metric("🔥 Hottest District",        hottest)
    c3.metric("🌧️ Wettest District",        wettest)
    c4.metric("⚠️ Most Stressed",           most_stressed)

    st.divider()

    # ---------------------------
    # OUTPUT 2 — DISTRICT DETAIL TABLE + CSV DOWNLOAD
    # ---------------------------
    st.subheader("📋 District Details")
    st.dataframe(results_df, width="stretch")

    csv = results_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download Results as CSV",
        data=csv,
        file_name="fasalalert_report.csv",
        mime="text/csv"
    )

    st.divider()

    # ---------------------------
    # OUTPUT 3 — CHOROPLETH MAP
    # ---------------------------
    st.subheader("🗺️ Stress Map")

    map_input = results_df.rename(columns={
        "District": "district",
        "State":    "state",
        "CSS":      "css_score",
        "Advisory": "advisory"
    })
    merged = join_weather_to_districts(gdf, map_input)

    if not merged.empty:
        map_obj = build_choropleth_map(merged)
        st.iframe(map_obj._repr_html_(), height=600)
    else:
        st.warning("Map could not render — district names may not match GeoJSON. "
                   "Results table above is still valid.")

    st.divider()

    # ---------------------------
    # OUTPUT 4 — HIGH STRESS ADVISORY PANELS
    # ---------------------------
    high_stress = results_df[results_df["CSS"] >= 6]

    if not high_stress.empty:
        st.subheader("🚨 High Stress Advisories")
        for _, row in high_stress.iterrows():
            st.error(
                f"**{row['District']}, {row['State']}**  |  "
                f"Crop: {row['Crop']}  |  "
                f"Stage: {row['Stage']}  |  "
                f"CSS: {row['CSS']}  |  "
                f"⚠️ {row['Advisory']}"
            )
    else:
        st.success("✅ No high-stress districts detected in your selection.")

else:
    st.info("👈 Select your parameters in the sidebar and click "
            "**Fetch & Analyse** to begin.")
