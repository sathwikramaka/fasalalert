# India this month: every district and crop in the field, from the dashboard snapshot
# (docs/assets/data.js, written by scripts/build_dashboard.py), so the numbers match
# the static page on GitHub Pages.
import json
import math
import re
from bisect import bisect_right
from collections import Counter
from datetime import date

import altair as alt
import branca.colormap as cm
import folium
import pandas as pd
import streamlit as st

from src.logic.spatial import EDGES, RAMP

CSS_EDGES = EDGES[1:-1]
LEVELS = {"Low": RAMP[1], "Moderate": RAMP[3], "High": RAMP[5]}
DRIVER = {"temp": "hot days", "rain": "rainfall", "humidity": "humid days"}
WET = ["#8a5a1f", "#c59a5b", "#e8d2aa", "#e9e9e6", "#acdad2", "#4fa79e", "#1d6c67"]
WEATHER = {  # name, place in obs/norm, unit, decimals, edges, colours from below to above normal
    "temp": ("Temperature", 0, "°C", 1, [-3, -1.5, -.5, .5, 1.5, 3],
             ["#2b62a3", "#6f9fd2", "#b5cfe9", "#e9e9e6", "#f2bea4", "#dc7d57", "#a83c22"]),
    "rain": ("Rainfall", 1, "mm", 0, [-50, -15, -5, 5, 15, 50], WET),
    "hum": ("Humidity", 2, "points", 0, [-15, -7, -2, 2, 7, 15], WET),
}


@st.cache_resource
def snapshot():
    js = open("docs/assets/data.js", encoding="utf-8").read()
    S = {k: json.loads(v) for k, v in re.findall(r"window\.(\w+) = (.*?);\n", js)}
    for d in S["FA"]["districts"]:
        for s in d["crops"].values():
            s["advice"] = re.sub(r"^HIGH ", "High ", s["advice"])  # the advice shouts
    return S


def one(x):  # one decimal rounded down, so 5.95 (Moderate) shows 5.9, not a High-looking 6.0
    return f"{math.floor(x * 10 + 1e-9) / 10:.1f}"


def stage_name(s):
    return s.replace("_", " ").capitalize()


def sgn(x, d=1):
    return ("±" if abs(x) < .5 * 10 ** -d else "+" if x > 0 else "−") + f"{abs(x):,.{d}f}"


def day(s):
    return f"{date.fromisoformat(s).day} {date.fromisoformat(s):%B}"


def delta(d, i):
    return d["obs"][i] - d["norm"][i]


def held(d):
    return f"Indian territory under {'Chinese' if d['held_by'] == 'China' else 'Pakistani'} occupation"


def score(d, layer):
    """(crop, its score) for the layer: the highest of any crop for "all", else that crop."""
    if layer == "all":
        return max(d["crops"].items(), key=lambda kv: kv[1]["css"], default=None)
    return (layer, d["crops"][layer]) if layer in d["crops"] else None


def fill(d, layer):
    if layer in WEATHER:
        _, i, _, _, edges, colours = WEATHER[layer]
        return colours[bisect_right(edges, delta(d, i))]
    s = score(d, layer)
    return RAMP[bisect_right(CSS_EDGES, s[1]["css"])] if s else None


def tip(d, layer):
    if layer in WEATHER:
        name, i, unit, dp, _, _ = WEATHER[layer]
        v = delta(d, i)
        unit = ("point" if round(abs(v)) == 1 else "points") if unit == "points" else unit
        value = f"{name} <b>{sgn(v, dp)} {unit}</b>"
    else:
        s = score(d, layer)
        value = f"{s[0].capitalize()}, score <b>{one(s[1]['css'])}</b>" if s else "No crop scored this month"
    return f"<b>{d['name']}</b>, {d['state']}<br>" + (f"{held(d)}<br>" if d.get("held_by") else "") + value


def popup(d, layer):
    row = lambda a, b: f"<tr><td>{a}</td><td style='text-align:right;padding-left:12px'>{b}</td></tr>"
    h = f"<b style='font-size:15px'>{d['name']}</b><br><span style='color:#5f6b64'>{d['state']}</span>"
    if d.get("held_by"):
        h += f"<p>{held(d)}.</p>"
    h += "<p style='margin:8px 0 2px'><b>Last 30 days against normal</b></p><table style='width:100%'>"
    for i, (name, unit, dp) in enumerate([("Temperature", "°C", 1), ("Rainfall", "mm", 0), ("Humidity", "%", 0)]):
        h += row(name, f"{d['obs'][i]:,.{dp}f} {unit} <i>{sgn(delta(d, i), dp)}</i>")
    h += "</table>"
    crops = sorted(d["crops"].items(), key=lambda kv: -kv[1]["css"])
    if d.get("held_by"):
        h += "<p><small>The crop calendar does not cover this area, so no crops are scored.</small></p>"
    elif crops:
        h += "<p style='margin:8px 0 2px'><b>Crops in the field</b></p><table style='width:100%'>" + "".join(
            row(f"{c.capitalize()}, {stage_name(s['stage']).lower()}",
                f"<span style='color:{LEVELS[s['cls']]}'>■</span> {s['cls']} {one(s['css'])}") for c, s in crops) + "</table>"
        c, s = (layer, d["crops"][layer]) if layer in d["crops"] else crops[0]
        h += f"<p style='margin-top:8px'><b>{c.capitalize()}:</b> {s['advice']}</p>"
    else:
        h += "<p><small>None of the six crops is in the field here this month.</small></p>"
    return f"<div style='min-width:240px;font-size:13px;line-height:1.4'>{h}</div>"


@st.cache_data(show_spinner="Drawing the map…")
def india_map(layer):
    """The map as an HTML page. No tile layer with boundaries: land and India's official
    boundary come from Natural Earth's India point of view; satellite imagery draws none."""
    S = snapshot()
    D = {str(d["id"]): d for d in S["FA"]["districts"]}
    m = folium.Map(location=[22, 82], zoom_start=5, tiles=None, prefer_canvas=True, min_zoom=3, max_zoom=12, zoom_snap=.25)
    m.get_root().header.add_child(folium.Element("<style>.leaflet-container{background:#d6dde0}</style>"))
    folium.GeoJson(S["FA_BASE"], interactive=False, control=False,
                   style_function=lambda f: {"fillColor": "#eceee9", "fillOpacity": 1, "color": "#b9bfb8", "weight": .6}).add_to(m)
    folium.TileLayer("Esri.WorldImagery", name="Satellite", overlay=True, show=False).add_to(m)
    feats = [{**f, "properties": {"fill": fill(d, layer), "tip": tip(d, layer), "pop": popup(d, layer)}}
             for f in S["FA_GEO"]["features"] for d in [D[str(f["properties"]["id"])]]]
    folium.GeoJson(
        {"type": "FeatureCollection", "features": feats}, name="Districts",
        style_function=lambda f: {"fillColor": f["properties"]["fill"] or "#000", "color": "#ffffff", "weight": .6,
                                  "fillOpacity": .85 if f["properties"]["fill"] else 0},
        highlight_function=lambda f: {"weight": 2, "color": "#1b2620"},
        tooltip=folium.GeoJsonTooltip(["tip"], labels=False),
        popup=folium.GeoJsonPopup(["pop"], labels=False, max_width=340),
    ).add_to(m)
    folium.GeoJson(S["FA_OUTLINE"], interactive=False, control=False,
                   style_function=lambda f: {"color": "#3d4a43", "weight": 1.3, "opacity": .9}).add_to(m)
    if layer in WEATHER:
        name, _, unit, _, e, colours = WEATHER[layer]
        cm.StepColormap(colours, index=[2 * e[0], *e, 2 * e[-1]], vmin=2 * e[0], vmax=2 * e[-1], tick_labels=[e[0], e[2], e[3], e[-1]],
                        caption=f"{name} against normal ({unit})").add_to(m)
    else:
        cm.StepColormap(RAMP, index=EDGES, vmin=0, vmax=10,
                        caption="Crop stress score (0 to 10)").add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)
    m.fit_bounds([[6.5, 68.1], [37.1, 97.4]], padding=(8, 8))
    return m.get_root().render()


S = snapshot()
F = S["FA"]
ds = F["districts"]
ok = [d for d in ds if "held_by" not in d]  # districts, not the occupied areas
pairs = [(d, c, s) for d in ds for c, s in d["crops"].items()]
month = f"{date.fromisoformat(F['end']):%B}"

st.title("Where crops in India are under weather stress")
st.markdown(f"We compared the last 30 days of weather in all **{len(ok)}** districts with what is normal, "
            f"and scored each crop at its current stage. Weather from {day(F['start'])} to {day(F['end'])}.")

counts = {c: sum(c in d["crops"] for d in ds) for c in F["crops"]}
names = {"all": "All crops in the field", **{c: f"{c.capitalize()} ({n})" for c, n in counts.items()},
         **{k: f"{v[0]} against normal" for k, v in WEATHER.items()}}
layer = st.radio("Show on the map", ["all", *[c for c in F["crops"] if counts[c]], *WEATHER],
                 format_func=names.get, horizontal=True)
st.iframe(india_map(layer), height=640)
st.caption("Score: Low under 3, Moderate 3 to 6, High 6 and over. "
           "Hover over a district for its score and click it for the weather, each crop's level and the advice. "
           "Blank districts have none of the six crops in the field. The dark line is India's official boundary, "
           "with the areas under Pakistani and Chinese occupation.")

# ---------- this month at a glance ----------
st.header(f"{month} at a glance")
n = Counter(s["cls"] for _, _, s in pairs)
in_field = sum(bool(d["crops"]) for d in ds)
st.markdown(f"Across {in_field} districts, {len(pairs)} crops are in the field this {month}. "
            f"**{n['High']}** of them are under high stress and **{n['Moderate']}** under moderate stress.")


def med(i):  # the middle district, as on the static page
    v = sorted(delta(d, i) for d in ok)
    return v[len(v) // 2]


stats = [
    (sum(delta(d, 0) > .5 for d in ok), "Districts warmer than normal", f"By more than half a degree. Typical district: {sgn(med(0))} °C."),
    (sum(delta(d, 1) < -5 for d in ok), "Districts with less rain than normal", f"By more than 5 mm. Typical district: {sgn(med(1), 0)} mm."),
    (sum(delta(d, 2) > 2 for d in ok), "Districts with more humid air than normal",
     f"By more than 2 points. Typical district: {sgn(med(2), 0)} {'point' if round(abs(med(2))) == 1 else 'points'}."),
]
for col, (k, label, note) in zip(st.columns(3), stats):
    col.metric(label, f"{k} of {len(ok)}", border=True)
    col.caption(note)

# ---------- crops in the field ----------
st.subheader("Crops in the field and their stress")
rows = []
for c in F["crops"]:
    ps = [s for _, cc, s in pairs if cc == c]
    if ps:
        stage = Counter(s["stage"] for s in ps).most_common(1)[0][0]
        label = f"{c.capitalize()}: {len(ps)} districts, mostly {stage_name(stage).lower()}"
        rows += [{"Crop": label, "Level": k, "Districts": sum(s["cls"] == k for s in ps), "order": i} for i, k in enumerate(LEVELS)]
chart = alt.Chart(pd.DataFrame(rows)).mark_bar().encode(
    x=alt.X("Districts:Q", stack="zero"),
    y=alt.Y("Crop:N", title=None, sort=None, axis=alt.Axis(labelLimit=360)),
    color=alt.Color("Level:N", scale=alt.Scale(domain=list(LEVELS), range=list(LEVELS.values())),
                    legend=alt.Legend(title=None, orient="top")),
    order="order:Q",
    tooltip=["Crop", "Level", "Districts"],
).properties(height=alt.Step(40))
st.altair_chart(chart, width="stretch")
off = [c.capitalize() for c in F["crops"] if not counts[c]]
if off:
    st.caption(f"Not in the field in {month}, between harvest and the next sowing: {', '.join(off)}.")

# ---------- most stressed ----------
st.subheader("Most stressed districts")
st.caption("The three highest scores for each crop in the field, with what is driving them and what farmers can do.")
top = [p for c in F["crops"] for p in sorted((p for p in pairs if p[1] == c), key=lambda p: -p[2]["css"])[:3]]
st.table(pd.DataFrame([{"District": d["name"], "State": d["state"], "Crop": c.capitalize(), "Stage": stage_name(s["stage"]),
                        "Level": s["cls"], "Score": f"{one(s['css'])}", "Advice": s["advice"],
                        "Main cause": DRIVER.get(s["driver"], "")} for d, c, s in top]).set_index("District"))

with open("docs/assets/fasalalert_snapshot.csv", "rb") as f:
    st.download_button("Download every district and crop (CSV)", f.read(), "fasalalert_snapshot.csv", "text/csv")
st.caption("A snapshot made by `scripts/build_dashboard.py`; NASA POWER's daily values run about five days behind. "
           "For fresh weather in the districts you choose:")
st.page_link("pick.py", label="Pick districts", icon="🔍")
