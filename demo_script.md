# FasalAlert — Live Demo Script
**Presenter:** Sathwik Ramaka (app and dashboard)
**Target Duration:** 5–6 minutes
**Setup:** the app open at https://fasalalert-iirs.streamlit.app (open it a few minutes before, in case it is asleep), or locally with `python main.py` at localhost:8501; internet on (no API key needed)

---

## INTRO (30 seconds)
Say:
"This is FasalAlert, a crop stress advisory for district agricultural
officers. It compares the last 30 days of weather in a district with what
is normal for the same days, and scores each crop at its growth stage.
The app has three pages: India this month, for the whole country; Pick
districts, which scores the districts you choose with fresh weather; and
How the score works."

---

## STEP 1 — Sidebar Setup (45 seconds)
Action: Click *Pick districts* at the top. In the sidebar, select the following:
- State → Punjab
- Districts → Ludhiana, Amritsar, Patiala, Bathinda, Gurdaspur
- Crop → Wheat
- Growth Stage → the stage wheat is at now in Punjab: Sowing in October,
  Vegetative November to January, Flowering in February, Grain filling in
  March, Harvest in April

Say:
"I've picked five wheat districts in Punjab. The growth stage matters:
wheat at grain filling is hurt by days above 35 °C, while at the
vegetative stage the limit is 28 °C. The app takes up to 20 districts
of one state at a time."

---

## STEP 2 — Fetch & Analyse (30 seconds)
Action: Click the "Fetch & Analyse" button.

Say:
"The app now gets the last 30 days of weather from NASA POWER at each
district's centre, compares it with the 2001–2025 normal for the same
days at the same point, and scores each district with our Crop Stress
Score, from 0 to 10."

---

## STEP 3 — Summary Metric Cards (30 seconds)
Action: Point to the 4 metric cards at the top.

Say:
"The four cards give the average Crop Stress Score of the selection, the
hottest district, the wettest, and the most stressed, so you get the
picture before reading the table."

---

## STEP 4 — District Detail Table (45 seconds)
Action: Scroll down to the table. Point to the columns.

Say:
"The table shows each district's 30-day average temperature, total
rainfall and average humidity against normal, how many days passed the
crop's heat and humidity limits against a normal year, the score, the
level and the advice."

Action: Click the "Download Results as CSV" button.

Say:
"With one click the results go to a CSV file for offline field use or
for sharing with block-level officers."

---

## STEP 5 — Stress Map (30 seconds)
Action: Scroll to the map. Hover over a district.

Say:
"The map colours each district by its score, within India's official
boundary. Hovering shows the score and the advice."

---

## STEP 6 — Advisory Panels (30 seconds)
Action: Scroll to the bottom.

Say, if a red panel is shown:
"Any district scoring 6 or more gets a red panel with the main cause and
what to do, for example drainage after heavy rain or irrigation in a
heatwave."

Say, if the green message is shown:
"None of these districts is under high stress this month. For scale: in
the March 2022 heatwave, Ludhiana, Karnal, Hisar, Ganganagar and Meerut had
16 to 18 days above 35 °C, against 5 to 9 in a normal year."

---

## STEP 7 — India This Month (45 seconds)
Action: Click *India this month* at the top. Click one of the darkest
districts, then scroll to the crops and the most stressed districts.

Say:
"This page runs the same score for all 594 districts and every crop in
the field this month, with the month's numbers, each crop's stress levels
and the most stressed districts. We refresh it by rerunning the scoring
script."

---

## CLOSING (30 seconds)
Say:
"To sum up, FasalAlert gives district agricultural officers one place to
see which crops are under weather stress, why, and what to do, for the
whole country or for the districts they pick. Thank you."

---

## Quick Troubleshooting (just in case)
| Problem | Fix |
|---|---|
| App won't start | Run `python main.py` from the project folder, after `pip install -r requirements.txt` |
| Browser doesn't open | Go to http://localhost:8501 manually |
| No data after clicking Fetch | Check the internet connection; NASA POWER may be busy, so wait a minute and try again |
