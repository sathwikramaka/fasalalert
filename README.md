<div align="center">

# 🌾 FasalAlert — Crop Stress & Weather Risk Advisory

**Which Indian districts' crops are under weather stress, and what should farmers do?**
The last 30 days of weather in every district compared with IMD climate normals, scored for each crop at its current growth stage, mapped across India with advice.

[![Live dashboard](https://img.shields.io/badge/Live_dashboard-Open-00d4ff?style=for-the-badge&logo=leaflet&logoColor=white)](https://sathwikramaka.github.io/fasalalert/)
[![Snapshot CSV](https://img.shields.io/badge/Snapshot-CSV-00ff88?style=for-the-badge&logo=databricks&logoColor=white)](docs/assets/fasalalert_snapshot.csv)
[![Team repo](https://img.shields.io/badge/Team_repo-SpatioFarm-f37626?style=for-the-badge&logo=github&logoColor=white)](https://github.com/SpatioFarm/fasalalert)

![Python](https://img.shields.io/badge/Python_3.12-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![GeoPandas](https://img.shields.io/badge/GeoPandas-139C5A?logo=pandas&logoColor=white)
![Folium](https://img.shields.io/badge/Folium-77B829?logo=leaflet&logoColor=white)
![Open-Meteo](https://img.shields.io/badge/Open--Meteo-FF8800)
![Leaflet](https://img.shields.io/badge/Leaflet-199900?logo=leaflet&logoColor=white)

<img src="docs/figures/dashboard.jpg" width="900" alt="Dashboard: map of Indian districts coloured by crop stress score, with the highest scores in Tamil Nadu">

</div>

---

## 📊 Key results

Snapshot for **6 November – 5 December 2026**, all 594 districts. Rerun `scripts/build_dashboard.py` for the latest 30 days.

| | Result |
|---|---|
| 🌡️ **Warmer than normal** | **447 of 566** districts compared by more than 0.5 °C; the typical district ran **+1.5 °C** |
| 🌧️ **Drier than normal** | **323 of 566** by more than 5 mm; typical district −7 mm |
| 🌾 **Crops in the field** | **606** crop scores across 446 districts: wheat (growing) in 363, sugarcane in 187, rice in 33, cotton in 23; maize and soybean are between seasons |
| 🚨 **High stress** | **65** crop scores in 44 districts, **41** of them in Tamil Nadu, all driven by rain: the north-east monsoon brought about 109 mm against a 250 mm normal |
| ✅ **Wheat** | 332 of 363 districts Low, 27 Moderate, 4 High |
| ⛰️ **Left out** | 28 hill-state districts whose normal is for a different altitude |
| ⏱️ **Runtime** | About 3 minutes for all districts, most of it pacing the free weather API |

## 🔍 What it does

- **Every district at once** — 30 days of weather for all 594 districts in one run, no API key.
- **Anomaly, not raw weather** — average temperature, total rain and average humidity against the IMD normal for the same days.
- **Crop- and stage-aware** — the ICAR crop calendar says which crops a district grows and what stage they are at; the Crop Stress Score (CSS, 0–10) uses per-crop, per-stage thresholds and weights, and separates heat from cold, excess rain from deficit, humid from dry.
- **Advice from the main cause** — each score comes with advice driven by the part of the weather that contributes most to it.
- **Two ways to use it** — a zoomable dashboard for the whole country, and a Streamlit app for any district, crop and stage you pick.

## 🛰️ Data

**Open-Meteo** daily weather (CC BY 4.0) · **IMD** district climate normals · **ICAR** crop calendar and stress thresholds · **GADM** district boundaries

## 🖥️ Dashboard

| Weather against normal | Dark mode |
|---|---|
| <img src="docs/figures/dashboard_rain.jpg" width="430" alt="Rainfall against normal for the last 30 days, drier districts in brown and wetter in teal"> | <img src="docs/figures/dashboard_dark.jpg" width="430" alt="The dashboard in dark mode, stress scores over a dark base map"> |
| **One district up close** | **Crops in the field** |
| <img src="docs/figures/dashboard_popup.jpg" width="430" alt="Popup for one district with its weather against normal, each crop's stress level and the advice"> | <img src="docs/figures/dashboard_crops.jpg" width="430" alt="Stacked bars of low, moderate and high stress districts for each crop in the field"> |

A single static page on GitHub Pages: pick a crop or a weather layer, change the base map, switch between light and dark mode, hover a district for its score and click it for the weather, each crop's level and the advice.
**[Open the live dashboard →](https://sathwikramaka.github.io/fasalalert/)**

## 🚀 Run it yourself

```bash
python -m venv .venv
.venv\Scripts\activate              # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

| Want to… | Do this |
|---|---|
| Use the app for any district, crop and stage | `python main.py` (opens Streamlit at http://localhost:8501) |
| See the dashboard locally | `python -m http.server 8766 -d docs` → http://localhost:8766 |
| Refresh the dashboard with the latest 30 days | `python scripts/build_dashboard.py` (about 3 minutes, writes `docs/assets/`) |
| Check the scoring | `python tests/test_pipeline.py` |

<details>
<summary><b>How the score works</b></summary>

```
CSS = [ w1 × f(ΔTemp) / Temp_threshold
      + w2 × f(ΔRain) / Rain_threshold
      + w3 × f(ΔHumidity) / Humidity_threshold ] × 10,   clamped to 0–10
```

- **Δ** is the last 30 days against the IMD normal for the same days: mean temperature, total rainfall, mean humidity.
- **f(Δ)** is sign-aware: heat, excess rain and high humidity use the threshold; cold, deficit and dry air use half of it.
- **Thresholds and weights** depend on crop and stage (`data/crop_thresholds.json`, from ICAR bulletins).
- **Stage** comes from the ICAR crop calendar's sowing and harvest months: the first month is sowing, the last is harvest, and the months between are split into growing, flowering and grain filling.

| CSS | Level | Action |
|---|---|---|
| under 3 | Low | No advisory needed |
| 3 to 6 | Moderate | Watch; the advice names what to check |
| 6 and over | High | Act now; the advice names the main cause |

</details>

<details>
<summary><b>Folder layout</b></summary>

```
src/gui/app.py             Streamlit app
src/logic/stress.py        CSS formula and classification
src/logic/spatial.py       GeoPandas and Folium map
src/utils/weather_api.py   30-day weather from Open-Meteo
src/utils/helpers.py       anomalies, normals for a date window, crop stage, advisory
scripts/build_dashboard.py scores every district for the dashboard
tests/                     test_pipeline.py (scoring checks), test_geo.py
docs/                      the dashboard (GitHub Pages): assets/ (data, CSV), figures/
data/                      district boundaries, IMD normals, crop calendar and thresholds
main.py                    starts the app
```

</details>

<details>
<summary><b>Changes in v2</b></summary>

The formula, thresholds and weights are unchanged; these fixes make the inputs compare like with like.

- **Weather over the same period as the normals.** The app compared one instant OpenWeatherMap reading and the last hour's rain with monthly normals (a mean temperature and a monthly rain total), so almost every district read as a rain deficit and the time of day set the temperature. It now uses Open-Meteo daily values for the last 30 days: mean temperature, total rain and mean humidity. Open-Meteo needs no key, so the API key is gone from the code.
- **Normals for the same days.** The 30-day window usually spans two months; the normal is built day by day from both, with rain shared out by days in the month.
- **Districts that share a name.** Aurangabad, Bilaspur, Hamirpur and Raigarh are in two states each; the app took the first state's normals for both. It now matches the state too.
- **Advice from the real main cause.** The advisory picked the largest raw difference, comparing °C with mm and %, so rain almost always won. It now picks the part with the largest share of the score.
- **Hill districts are screened on the dashboard.** Where the 30-day mean temperature is more than 6 °C from the normal, the normal clearly belongs to a different altitude (Uttarkashi −26 °C, Jammu +9 °C); those 28 districts are greyed out rather than scored.
- **Tests and tooling.** `tests/test_pipeline.py` called the advisory with arguments it does not take; it is now a set of checks for the points above. The dev container started a second Streamlit server from `main.py`; it now runs the app directly. Streamlit calls that are past their removal date are replaced.

</details>

## ⚠️ Limitations

The normals file shares 33 rounded profiles across 593 districts, mostly one per state, so anomalies are only as local as the state; hill districts inside the 6 °C screen can still be off. The thresholds are absolute temperatures (such as 35 °C) used to scale anomalies, so temperature rarely moves the score and rain dominates. A rain deficit counts as stress at every stage, including harvest. Weather is taken at one point, the district centre, and the stage comes from the calendar month, not from fields. The dashboard is a snapshot; it is as fresh as the last run of `scripts/build_dashboard.py`.

## 👥 Team

SpatioFarm · Python project, M.Sc. Agriculture Analytics (DAU · AAU · IIRS-ISRO), 2026

| Member | Built |
|---|---|
| **Sathwik Ramaka** | `app.py` — Streamlit app, dashboard · [LinkedIn](https://www.linkedin.com/in/sathwikramaka/) · [GitHub](https://github.com/sathwikramaka) |
| **Swathi A Patil** | `stress.py`, `crop_thresholds.json`, `crop_calendar.json` |
| **Kadiri Yaswanthi** | `weather_api.py` — weather data · [LinkedIn](https://www.linkedin.com/in/kadiri-yaswanthi-9a632b204/) · [GitHub](https://github.com/YASWANTHI2410) |
| **Himanshu Bhanja** | `spatial.py`, `helpers.py`, repo setup · [LinkedIn](https://www.linkedin.com/in/himanshu-bhanja-70362a2bb/) |

<sub>This is a fork of the team repository [SpatioFarm/fasalalert](https://github.com/SpatioFarm/fasalalert). Weather data by [Open-Meteo.com](https://open-meteo.com/).</sub>
