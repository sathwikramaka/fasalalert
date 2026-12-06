# spatial.py
# Member 4 — Himanshu
# This file handles all spatial operations:
# 1. Loading India's districts, with the regions the district file leaves out
# 2. The point inside each district where weather is taken
# 3. Spatial join of weather results to district polygons
# 4. Building the Folium choropleth map

import branca.colormap as cm
import folium
import geopandas as gpd
import pandas as pd

DISTRICTS = "data/india_districts.geojson"         # GADM level 2, 594 districts
EXTRA     = "data/india_extra_regions.geojson"     # PoK, Gilgit-Baltistan, Aksai Chin, Shaksgam
BASE      = "data/base_map.geojson"                # India and neighbours, India's point of view

# GADM has old or misspelt names; these are the current ones (and the crop calendar's)
STATES = {
    "Orissa": "Odisha",
    "Uttaranchal": "Uttarakhand",
    "Andaman and Nicobar": "Andaman and Nicobar Islands",
    "Dadra and Nagar Haveli": "Dadra and Nagar Haveli and Daman and Diu",
    "Daman and Diu": "Dadra and Nagar Haveli and Daman and Diu",
}
RENAME = {  # (GADM district, GADM state): (district, state)
    ("Ladakh (Leh)", "Jammu and Kashmir"):             ("Leh", "Ladakh"),
    ("Kargil", "Jammu and Kashmir"):                   ("Kargil", "Ladakh"),
    ("Anantnag (Kashmir South)", "Jammu and Kashmir"): ("Anantnag", "Jammu and Kashmir"),
    ("Baramula (Kashmir North)", "Jammu and Kashmir"): ("Baramulla", "Jammu and Kashmir"),
    ("Kupwara (Muzaffarabad)", "Jammu and Kashmir"):   ("Kupwara", "Jammu and Kashmir"),
    ("Bagdam", "Jammu and Kashmir"):                   ("Budgam", "Jammu and Kashmir"),
    ("Punch", "Jammu and Kashmir"):                    ("Poonch", "Jammu and Kashmir"),
    ("Junagadh", "Daman and Diu"):                     ("Diu", "Dadra and Nagar Haveli and Daman and Diu"),
}

# Crop Stress Score colours, light to dark, and the score at each step
RAMP  = ["#fbe7cf", "#f6c793", "#ee9f5c", "#d9743a", "#b04c20", "#7a3014"]
EDGES = [0, 1.5, 3, 4.5, 6, 8, 10]


# ─────────────────────────────────────────
# FUNCTION 1 — Load India's districts
# ─────────────────────────────────────────
def load_districts(geojson_path=DISTRICTS, extra=True):
    """District polygons with current `district` and `state` names. GADM's names stay
    in NAME_2 / NAME_1. With extra=True, the parts of India that GADM leaves out are
    added as four more rows (held_by says who occupies them)."""
    gdf = gpd.read_file(geojson_path).to_crs(epsg=4326)
    gdf["district"] = gdf["NAME_2"]
    gdf["state"] = gdf["NAME_1"].replace(STATES)
    for (name, state), new in RENAME.items():
        hit = (gdf["NAME_2"] == name) & (gdf["NAME_1"] == state)
        gdf.loc[hit, ["district", "state"]] = new
    gdf["held_by"] = None
    if extra:
        more = gpd.read_file(EXTRA).to_crs(epsg=4326)
        more["NAME_2"], more["NAME_1"] = more["district"], more["state"]
        gdf = pd.concat([gdf, more.drop(columns="km2")], ignore_index=True)
    return gdf


# ─────────────────────────────────────────
# FUNCTION 2 — Point where weather is taken
# ─────────────────────────────────────────
def weather_points(gdf):
    """The centroid, or a point inside the district when the centroid falls outside
    it (curved coasts, island groups)."""
    c = gdf.geometry.to_crs(6933).centroid.to_crs(4326)
    inside = c.within(gdf.geometry)
    return c.where(inside, gdf.geometry.representative_point())


def get_centroid(district_name, state_name, gdf):
    # Filter the GeoDataFrame to find the matching district
    match = gdf[
        (gdf["district"].str.lower() == district_name.lower()) &
        (gdf["state"].str.lower() == state_name.lower())
    ]

    # If no match found, return None
    if match.empty:
        return None, None

    point = weather_points(match).iloc[0]
    return point.y, point.x


# ─────────────────────────────────────────
# FUNCTION 3 — Join weather results to GDF
# ─────────────────────────────────────────
def join_weather_to_districts(gdf, results_df):
    # results_df must have columns: district, state, css_score
    return gdf.merge(results_df, on=["district", "state"], how="inner")


# ─────────────────────────────────────────
# FUNCTION 4 — Build Folium choropleth map
# ─────────────────────────────────────────
def build_choropleth_map(merged_gdf):
    # No tile layer: tiles draw other countries' boundaries over Indian territory.
    # Land comes from base_map.geojson, which follows India's official boundary.
    india_map = folium.Map(location=[23, 80], zoom_start=5, tiles=None)
    india_map.get_root().header.add_child(
        folium.Element("<style>.leaflet-container{background:#d6dde0}</style>"))

    base = gpd.read_file(BASE)
    folium.GeoJson(
        base,
        style_function=lambda f: {
            "fillColor": "#eceee9", "fillOpacity": 1,
            "color": "#3d4a43" if f["properties"]["name"] == "India" else "#b9bfb8",
            "weight": 1.4 if f["properties"]["name"] == "India" else 0.6,
        },
        control=False,
    ).add_to(india_map)
    folium.TileLayer("Esri.WorldImagery", name="Satellite", overlay=True, show=False).add_to(india_map)

    colours = cm.StepColormap(RAMP, index=EDGES, vmin=0, vmax=10,
                              caption="Crop Stress Score (0 = no stress, 10 = severe)")
    folium.GeoJson(
        merged_gdf[["district", "state", "css_score", "advisory", "geometry"]],
        name="Crop Stress Score",
        style_function=lambda f: {
            "fillColor": colours(f["properties"]["css_score"]), "fillOpacity": 0.85,
            "color": "#ffffff", "weight": 0.8,
        },
        tooltip=folium.GeoJsonTooltip(
            fields=["district", "state", "css_score", "advisory"],
            aliases=["District:", "State:", "Stress Score:", "Advisory:"],
            localize=True
        )
    ).add_to(india_map)
    colours.add_to(india_map)
    folium.LayerControl(collapsed=False).add_to(india_map)

    (x0, y0, x1, y1) = merged_gdf.total_bounds
    india_map.fit_bounds([[y0, x0], [y1, x1]], max_zoom=8)
    return india_map
