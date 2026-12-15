<div align="center">

# 🌾 FasalAlert — Crop Stress & Weather Risk Advisory

**Which Indian districts' crops are under weather stress, and what should farmers do?**
The last 30 days of weather in every district compared with the normal for the same days, scored for each crop at its current growth stage, and mapped across the whole of India with advice.

[![Streamlit app](https://img.shields.io/badge/Streamlit_app-Open-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://fasalalert-iirs.streamlit.app)
[![Static map](https://img.shields.io/badge/Static_map-Open-00d4ff?style=for-the-badge&logo=leaflet&logoColor=white)](https://sathwikramaka.github.io/fasalalert/)
[![Snapshot CSV](https://img.shields.io/badge/Snapshot-CSV-00ff88?style=for-the-badge&logo=databricks&logoColor=white)](docs/assets/fasalalert_snapshot.csv)

[![tests](https://github.com/sathwikramaka/fasalalert/actions/workflows/tests.yml/badge.svg)](https://github.com/sathwikramaka/fasalalert/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python_3.12-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![GeoPandas](https://img.shields.io/badge/GeoPandas-139C5A?logo=pandas&logoColor=white)
![Folium](https://img.shields.io/badge/Folium-77B829?logo=leaflet&logoColor=white)
![NASA POWER](https://img.shields.io/badge/NASA_POWER-0B3D91?logo=nasa&logoColor=white)
![Leaflet](https://img.shields.io/badge/Leaflet-199900?logo=leaflet&logoColor=white)

<a href="https://fasalalert-iirs.streamlit.app"><img src="docs/figures/app.jpg" width="900" alt="The Streamlit app: map of India within its official boundary, districts coloured by crop stress score, with the highest scores on the south-east coast"></a>

</div>

🎬 **[Walkthrough of the live app (54 s video)](docs/media/walkthrough.mp4)**

---

## 🧭 Where to use it

| | Streamlit app | Static map |
|---|---|---|
| **Where** | [fasalalert-iirs.streamlit.app](https://fasalalert-iirs.streamlit.app) | [sathwikramaka.github.io/fasalalert](https://sathwikramaka.github.io/fasalalert/) |
| **What** | Everything, on three pages. *India this month*: the map of every district and crop, the month's numbers, the crops in the field and the most stressed districts. *Pick districts*: fresh weather for up to 20 districts of one state, for the crop and stage you choose. *How the score works*: the method, the team and the data | The *India this month* map and numbers only |
| **Weather** | *India this month* reads the snapshot below; *Pick districts* fetches from NASA POWER when you click *Fetch & Analyse* | The snapshot below |
| **Built with** | Streamlit, Folium and Altair, on Streamlit Community Cloud | HTML and Leaflet, on GitHub Pages |

Both read the same snapshot, `docs/assets/data.js`, which `scripts/build_dashboard.py` writes after scoring every district in Python, so their numbers match. The app sleeps after 12 hours without visitors and takes a moment to wake up; the static map, plain files served by GitHub Pages, opens at once. To run the app on your own computer, see [Run it yourself](#-run-it-yourself).

## 📊 Key results

Snapshot for **2 November – 1 December 2026**, all 594 districts. Rerun `scripts/build_dashboard.py` for the latest 30 days.

| | Result |
|---|---|
| 🌡️ **Warmer than normal** | **398 of 594** districts by more than 0.5 °C, 53 cooler; the typical district ran **+0.8 °C** |
| 🌧️ **Rain** | **182** districts drier than normal by more than 5 mm, **223** wetter; typical district −2 mm |
| 🌾 **Crops in the field** | **623** crop scores across 462 districts: wheat (growing) in 378, sugarcane in 188, rice (grain filling) in 34, cotton (harvest) in 23; maize and soybean are between seasons |
| 🚨 **High stress** | **12** crop scores in 9 districts, all driven by rain and all a wet harvest. Andhra Pradesh and Telangana had about 139 mm against 50 at the cotton and sugarcane harvest; Dindigul and Karur in Tamil Nadu about 228 mm against 133 at the sugarcane harvest. A dry month at harvest no longer counts (see *No drought at harvest* below) |
| 🔥 **Heat and humidity** | A warm November gave wheat in seven districts of Punjab and Haryana **16–23 days above its 28 °C limit**, against 7–12 in a normal year, worth about a point: Low for now. Hot days are the main cause of 69 crop scores and humid days of 78, all Low; rain drives every Moderate and High score |
| ✅ **Wheat** | 375 of 378 districts Low, 3 Moderate (rain), none High |
| 🗺️ **The whole of India** | 594 districts plus Pakistan-occupied Kashmir, Gilgit-Baltistan, Aksai Chin and the Shaksgam Valley, about 116,000 km² that the district file leaves out; their weather is on the map too |
| ⏱️ **Runtime** | About 5 minutes for all districts, most of it waiting on NASA POWER |

## 🔍 What it does

- **Every district at once** — 30 days of weather for all 594 districts in one run, from NASA POWER, no API key.
- **Like for like** — the weather and its normal come from the same source at the same point: the 30-day mean temperature, total rain, mean humidity and the number of hot and humid days against the 2001–2025 normal for the same days.
- **Crop- and stage-aware** — the crop calendar says which crops a district grows and what stage they are at; the Crop Stress Score (CSS, 0–10) uses per-crop, per-stage thresholds and weights, counts the days over each crop's heat and humidity limits, and separates excess rain from a deficit (a deficit at harvest does not count).
- **Advice from the main cause** — each score comes with advice driven by the part of the weather that contributes most to it.
- **The whole of India** — the maps follow India's official boundary, with Pakistan-occupied Kashmir, Gilgit-Baltistan, Aksai Chin and the Shaksgam Valley. No tile layer draws other boundaries across it.

## 🛰️ Data

**NASA POWER** daily weather and 2001–2025 climatology · **crop calendar and stress thresholds** compiled by the team from ICAR sources · **GADM** district boundaries · **Natural Earth** India's boundary and neighbouring land, India's point of view

Each file, where it comes from and its terms: [`data/README.md`](data/README.md).

## 🖥️ Dashboard

| Weather against normal | Dark mode |
|---|---|
| <img src="docs/figures/dashboard_rain.jpg" width="430" alt="Rainfall against normal for the last 30 days, drier districts in brown and wetter in teal"> | <img src="docs/figures/dashboard_dark.jpg" width="430" alt="The dashboard in dark mode, stress scores over a dark base map"> |
| **One district up close** | **Crops in the field** |
| <img src="docs/figures/dashboard_popup.jpg" width="430" alt="Popup for one district with its weather against normal, each crop's stress level and the advice"> | <img src="docs/figures/dashboard_crops.jpg" width="430" alt="Stacked bars of low, moderate and high stress districts for each crop in the field"> |
| **The whole of India** | **On a phone** |
| <img src="docs/figures/dashboard_kashmir.jpg" width="430" alt="Jammu and Kashmir and Ladakh within India's official boundary, including Gilgit-Baltistan and Aksai Chin, with the temperature for Aksai Chin on hover"> | <img src="docs/figures/dashboard_phone.jpg" width="200" alt="The dashboard on a phone, the whole of India fitting the screen"> |

The static map on GitHub Pages; the app's *India this month* page shows the same map and numbers. Pick a crop or a weather layer, switch between plain and satellite maps and between light and dark mode, hover a district for its score and click it for the weather, each crop's level and the advice.
**[Open the Streamlit app →](https://fasalalert-iirs.streamlit.app)** · **[Open the static map →](https://sathwikramaka.github.io/fasalalert/)**

## 🚀 Run it yourself

```bash
python -m venv .venv
.venv\Scripts\activate              # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

| Want to… | Do this |
|---|---|
| Run the Streamlit app on your computer | `python main.py` (opens http://localhost:8501) |
| Open the static map locally | `python -m http.server 8766 -d docs` → http://localhost:8766 |
| Refresh the app's and the static map's data with the latest 30 days | `python scripts/build_dashboard.py` (about 5 minutes, writes `docs/assets/`), then push |
| Check the scoring, the map data and the app | `python tests/test_pipeline.py`, `python tests/test_geo.py` and `python tests/test_app.py` (run on every push) |
| Put the app online | Done: [fasalalert-iirs.streamlit.app](https://fasalalert-iirs.streamlit.app) runs from `main` on [Streamlit Community Cloud](https://share.streamlit.io) (main file `src/gui/app.py`, Python 3.12) and updates itself after each push |
| Remake the normals or the boundary files | `python scripts/make_normals.py`, `python scripts/make_boundaries.py` (once; the results are in `data/`) |

<details>
<summary><b>How the score works</b></summary>

```
CSS = [ w1 × max(0, hot days − normal hot days) / days
      + w2 × f(ΔRain) / Rain_threshold
      + w3 × max(0, humid days − normal humid days) / days ] × 10,   clamped to 0–10
```

- **Hot days** are the days in the last 30 whose maximum temperature passed the crop's heat limit at its stage (`temp_threshold`, such as 35 °C for wheat at grain filling). The normal count is the share of such days in the same months of 2001–2025 at the same point, so only heat beyond a normal year scores. Cold is not scored.
- **Humid days** count the same way: days whose average humidity passed the crop's humidity limit (`humidity_threshold`, such as 75 % for wheat at grain filling), beyond a normal year. Dry air is not scored.
- **ΔRain** is the last 30 days' total rainfall against the 2001–2025 normal for the same days, at the same point and from the same source (NASA POWER).
- **f(ΔRain)** is sign-aware: excess rain uses the threshold, a deficit half of it. At harvest a deficit scores nothing: every crop's harvest note names rain as the harm (lodging, shattering, mould, lost sucrose), not a dry month.
- **Thresholds and weights** depend on crop and stage (`data/crop_thresholds.json`, from ICAR bulletins).
- **Stage** comes from the crop calendar's sowing and harvest months: the first month is sowing, the last is harvest, and the months between are split into vegetative (shown as "growing" on the dashboard), flowering and grain filling.

| CSS | Level | Action |
|---|---|---|
| under 3 | Low | No action needed |
| 3 to 6 | Moderate | Watch; the advice names what to check |
| 6 and over | High | Act now; the advice names the main cause |

</details>

<details>
<summary><b>Folder layout</b></summary>

```
src/gui/app.py               the Streamlit app: its three pages, india.py, pick.py and how.py
src/gui/india.py             India this month: the map, numbers, crops and most stressed districts
src/gui/pick.py              Pick districts: fresh weather for the districts, crop and stage you choose
src/gui/how.py               How the score works, the team and the data
src/logic/stress.py          CSS formula and classification
src/logic/spatial.py         districts with current names, weather points, Folium map
src/utils/weather_api.py     30-day weather and normals from NASA POWER
src/utils/helpers.py         anomalies, normals for a date window, crop stage, advisory
scripts/build_dashboard.py   scores every district and writes the snapshot both maps read
scripts/make_normals.py      monthly normals for every district (run once)
scripts/make_boundaries.py   India's boundary, the regions GADM leaves out, base map (run once)
tests/                       test_pipeline.py (scoring), test_geo.py (map data), test_app.py (every app page runs)
docs/                        the static map (GitHub Pages): index.html, assets/ (snapshot, CSV), figures/
data/                        boundaries, normals, crop calendar and thresholds; sources in data/README.md
main.py                      starts the Streamlit app
```

</details>

<details>
<summary><b>Changes in v3</b></summary>

- **The whole of India on every map.** The district file (GADM) stops Jammu and Kashmir at the Line of Control, so Pakistan-occupied Kashmir, Gilgit-Baltistan, Aksai Chin and the Shaksgam Valley were missing, and the Esri and OpenStreetMap tiles drew other boundaries across India. These areas are now added from Natural Earth's India point of view (about 116,000 km²) and shown with their weather, and the tiles are replaced by land and India's boundary drawn from the same source. Satellite imagery, which draws no boundaries, stays as an option.
- **Temperature that counts.** The heat thresholds are absolute temperatures (35 °C for wheat at grain filling), but the score divided the temperature *difference* from normal by them, so a district 3 °C warmer than usual added well under one point, and temperature drove 3 of 623 crop scores. The score now counts the days whose maximum temperature passed the crop's limit, beyond the number in a normal year (the share of such days in the same months of 2001–2025, at the same point). Counting days alone would flag normal weather: this November, wheat's 28 °C limit was passed on at least half the days in 184 districts, where a normal November passes it on about two days in three. In the March 2022 heatwave, Ludhiana, Karnal, Hisar, Ganganagar and Meerut had 16–18 days above 35 °C against 5–9 normally, worth 1.5–2.1 points for wheat at grain filling; the old formula gave 0.15–0.5. March 2023 scores 0.
- **Humidity that counts.** Humidity had the same mix-up: an absolute limit (85 % for soybean at flowering) divided a difference from normal in percentage points, and drier-than-normal air scored against an unsourced half-size limit. So in Indore, Dewas and Bhopal the record-dry August 2023 scored higher for soybean than the wet August 2022. The score now counts the days whose average humidity passed the crop's limit, beyond a normal year, the same way as hot days: 25–29 humid days against 19–23 normally in August 2022 give 0.5–0.9 points, and 12–15 in August 2023 give 0. Dry air is no longer scored.
- **No drought at harvest.** A rain deficit counted as stress at every stage, but every crop's harvest note in `crop_thresholds.json` names rain as the harm at harvest. Thanjavur's sugarcane at harvest scored 16.9 (capped at 10) for a dry November alone; a deficit at harvest now scores nothing. Counting wet- and dry-spell days, the way heat and humidity are scored, was tried and dropped: it loses the amount of rain, and the record-dry August 2023 in Indore barely registered.
- **Real normals, from the same source as the weather.** `imd_district_normals.csv` was not district data: its 593 districts shared 33 rounded profiles, about one per state, so a hill district got the plains' normal (Uttarkashi read 26 °C colder than "normal"). Weather and normals now both come from NASA POWER at each district's own point: daily values for the last 30 days, and the 2001–2025 monthly climatology. The 6 °C screen that hid 28 hill districts is no longer needed and is gone.
- **Current names.** Odisha, Uttarakhand, Ladakh (Leh and Kargil), Budgam, Baramulla, Poonch, and Diu, which GADM labels "Junagadh". Diu was taking the crops of Junagadh in Gujarat; the calendar is now matched on district and state.
- **No made-up numbers.** The app filled in 30 °C, 50 mm and 70 % for any district without a normal and scored it anyway; it now leaves the district out and says so.
- **Everything in the Streamlit app.** The app scored only the districts you picked, and the national map lived on a separate static page. The app now has three pages, with the national map, the month's numbers, the crops in the field and the most stressed districts built in Streamlit from the same snapshot, and it is online at [fasalalert-iirs.streamlit.app](https://fasalalert-iirs.streamlit.app).
- **Smaller fixes.** The app and `main.py` work from any folder; the 20-district limit in the app is enforced; the Folium map uses the same colours as the dashboard; a Low score no longer says conditions are normal; the old OpenWeatherMap output file, an unused CSV helper and empty README stubs are removed; `test_geo.py` now checks the map data; tests run on every push; MIT licence for the code.

</details>

<details>
<summary><b>Changes in v2</b></summary>

- **Weather over the same period as the normals.** The app compared one instant OpenWeatherMap reading and the last hour's rain with monthly normals, so almost every district read as a rain deficit and the time of day set the temperature. It now uses daily values for the last 30 days, and the API key is gone from the code.
- **Normals for the same days.** The 30-day window usually spans two months; the normal is built day by day from both.
- **Districts that share a name.** Aurangabad, Bilaspur, Hamirpur and Raigarh are in two states each; the app took the first state's values for both. It now matches the state too.
- **Advice from the real main cause.** The advisory picked the largest raw difference, comparing °C with mm and %, so rain almost always won. It now picks the part with the largest share of the score; a score of 0 names none.
- **Tests and tooling.** `tests/test_pipeline.py` called the advisory with arguments it does not take; it is now a set of checks. The dev container started a second Streamlit server; it now runs the app directly. Streamlit calls past their removal date are replaced.

</details>

## ⚠️ Limitations

- **Heat and humidity only above their limits.** Cold and dry air are not scored, because the thresholds give no lower limits. The values come from a model grid about 50 km wide, which smooths peaks, so hot days read lower than a field thermometer would.
- **Humid days mostly count in the monsoon season.** The humidity is a 24-hour average, and NASA POWER reads the irrigated north-west very dry in winter (Ludhiana averaged 26 % in November 2026), so the humidity part almost never scores for winter wheat there. Where a limit is passed on nearly every day of a normal month (Nagpur at 80 % in August), more humid days cannot show either.
- **The rain deficit keeps an unsourced limit.** Colder-than-normal weather, drier-than-normal air and a rain deficit all used the same unsourced default, half the main threshold. The first two are gone; the rain deficit stays because it ranks known droughts correctly (the record-dry August 2023 scores 8.9 for soybean at flowering in Indore), while the dry-air branch got the wet and dry Augusts the wrong way round.
- **Coarse weather.** One point per district, on NASA POWER's grid of about 50 km; small or hilly districts share a cell with their neighbours.
- **Calendar, not fields.** The crop calendar is mostly one per state, and the stage comes from the month, not from what is in the ground. A rain deficit counts as stress at every stage but harvest.
- **Boundaries from about 2011.** GADM has 594 districts; districts made since then are inside their parent district. Names are brought up to date, the lines are not.
- **A snapshot.** The dashboard is as fresh as the last run of `scripts/build_dashboard.py`; NASA POWER's daily values run about five days behind.

## 📄 Licence

The code is under the [MIT licence](LICENSE). The data keep their own terms, listed in [`data/README.md`](data/README.md): GADM boundaries are for academic and non-commercial use only, Natural Earth is public domain, and NASA POWER asks for the acknowledgement below.

## 👥 Team

Python project, M.Sc. Agriculture Analytics (DAU · AAU · IIRS-ISRO), 2026

| Member | Built |
|---|---|
| **Sathwik Ramaka** | the Streamlit app (`src/gui/`) and the static map (`docs/`, `build_dashboard.py`) · [LinkedIn](https://www.linkedin.com/in/sathwikramaka/) · [GitHub](https://github.com/sathwikramaka) |
| **Swathi A Patil** | `stress.py`, `crop_thresholds.json`, `crop_calendar.json` |
| **Kadiri Yaswanthi** | `weather_api.py` — weather data · [LinkedIn](https://www.linkedin.com/in/kadiri-yaswanthi-9a632b204/) · [GitHub](https://github.com/YASWANTHI2410) |
| **Himanshu Bhanja** | `spatial.py`, `helpers.py`, repo setup · [LinkedIn](https://www.linkedin.com/in/himanshu-bhanja-70362a2bb/) |

<sub>These data were obtained from the NASA Langley Research Center (LaRC) POWER Project funded through the NASA Earth Science/Applied Science Program.</sub>
