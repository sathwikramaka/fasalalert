"""India's official boundary for the maps, from Natural Earth's India point-of-view
countries (public domain). Run once; writes two small files to data/:

  india_extra_regions.geojson  parts of India that the district file leaves out:
                               Pakistan-occupied Kashmir, Gilgit-Baltistan, Aksai Chin
                               and the Shaksgam Valley
  base_map.geojson             India and its neighbours as land, drawn under the districts,
                               so no tile layer draws other boundaries over the map

    python scripts/make_boundaries.py
"""
import os
import sys
import tempfile
import urllib.request

import geopandas as gpd
import shapely

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
os.chdir(ROOT)
from src.logic.spatial import load_districts

NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
BOX = shapely.box(44, -16, 121, 57)  # India and neighbours, as far as the map pans
KM2 = 6933  # equal-area CRS for areas


def natural_earth(name):
    path = os.path.join(tempfile.gettempdir(), name + ".geojson")
    if not os.path.exists(path):
        print("downloading", name)
        urllib.request.urlretrieve(NE + name + ".geojson", path)
    return gpd.read_file(path)


def polygons(g):
    """Drop the stray lines and points that intersections leave behind."""
    return shapely.MultiPolygon([p for part in shapely.get_parts(g) for p in shapely.get_parts(part)
                                 if p.geom_type == "Polygon"])


countries = natural_earth("ne_10m_admin_0_countries_ind")  # India's point of view
regions = natural_earth("ne_10m_admin_1_states_provinces")  # who holds each part today

# 1. What the district file leaves out: India minus the districts, big pieces only
india = countries.loc[countries.ADM0_A3 == "IND"].geometry.union_all()
gap = india.difference(shapely.make_valid(load_districts(extra=False).geometry.union_all()))
pieces = gpd.GeoSeries([gap], crs=4326).explode(index_parts=False)
pieces = pieces[pieces.to_crs(KM2).area > 1e10]  # > 10,000 km²; the rest are coastline slivers
gap = pieces.union_all()

# 2. Name the parts by the province that holds them; the slivers left over along the
#    Line of Control join the part they share most border with
held = {"Northern Areas": ("Gilgit-Baltistan", "Ladakh", "Pakistan"),
        "Azad Kashmir": ("Pakistan-occupied Kashmir", "Jammu and Kashmir", "Pakistan"),
        "Xinjiang": ("Aksai Chin", "Ladakh", "China"), "Xizang": ("Aksai Chin", "Ladakh", "China")}
parts = {}
for prov, key in held.items():
    p = regions.loc[regions["name"] == prov].geometry.union_all().intersection(gap)
    parts[key] = parts[key].union(p) if key in parts else p
rest = gap.difference(shapely.union_all(list(parts.values())))
for frag in getattr(rest, "geoms", [rest]):
    if frag.is_empty or frag.area == 0:
        continue
    key = max(parts, key=lambda k: frag.boundary.intersection(parts[k].buffer(1e-6)).length)
    parts[key] = parts[key].union(frag)

rows = []
for (name, state, by), geom in parts.items():
    if by == "China":  # Shaksgam is apart from Aksai Chin, west of the Karakoram Pass
        for g in getattr(geom, "geoms", [geom]):
            west = g.representative_point().x < 77.8
            rows.append(("Shaksgam Valley" if west else name, state, by, g))
    else:
        rows.append((name, state, by, geom))
extra = gpd.GeoDataFrame(rows, columns=["district", "state", "held_by", "geometry"], crs=4326)
extra = extra.dissolve(by=["district", "state", "held_by"], as_index=False)
extra["geometry"] = extra.geometry.apply(polygons)  # unsimplified: edges shared with the districts
extra["km2"] = (extra.to_crs(KM2).area / 1e6).round().astype(int)
extra.to_file("data/india_extra_regions.geojson", driver="GeoJSON")
print(extra[["district", "state", "held_by", "km2"]].to_string(index=False))

# 3. Base map: India and every neighbour as land, clipped to the box around India
land = countries[countries.intersects(BOX)][["NAME_EN", "geometry"]].rename(columns={"NAME_EN": "name"})
land["geometry"] = land.geometry.intersection(BOX).apply(polygons).simplify(0.02)
land = land[~land.geometry.is_empty]
land.to_file("data/base_map.geojson", driver="GeoJSON")
print(len(land), "countries in the base map:", ", ".join(sorted(land.name)))
