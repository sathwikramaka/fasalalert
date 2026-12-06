# Data

The MIT licence in the repository root covers the code only. Each data file keeps the terms of its source.

| File | What it is | Source and terms |
|---|---|---|
| `india_districts.geojson` | 594 district boundaries (GADM level 2, about 2011). Names are brought up to date when loaded, in `src/logic/spatial.py` | [GADM](https://gadm.org/license.html): free for academic and other non-commercial use; redistribution and commercial use need GADM's permission |
| `india_extra_regions.geojson` | The parts of India the district file leaves out: Pakistan-occupied Kashmir, Gilgit-Baltistan, Aksai Chin and the Shaksgam Valley. Made by `scripts/make_boundaries.py` | [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) admin-0 countries from India's point of view, public domain |
| `base_map.geojson` | India and its neighbours as land, for the maps, so no tile layer draws other boundaries across India. Made by `scripts/make_boundaries.py` | Natural Earth, India's point of view, public domain |
| `normals_nasa_power.csv` | Monthly normals for every district (mean temperature °C, rain mm/day, relative humidity %), and for each crop limit the share of days whose maximum temperature (`tmax_above_35` and so on) or average humidity (`rh_above_75` and so on) passed it, 2001–2025, at each district's weather point. Made by `scripts/make_normals.py` | [NASA POWER](https://power.larc.nasa.gov/) climatology (MERRA-2), free to use with acknowledgement |
| `crop_calendar.json` | Sowing and harvest months of six crops for each district, mostly one calendar per state | Compiled by the team from ICAR's state crop calendars |
| `crop_thresholds.json` | Stress thresholds and weights for each crop and growth stage | Compiled by the team from ICAR bulletins; sources listed in the file |

The daily weather is fetched from NASA POWER when the app or `scripts/build_dashboard.py` runs.

*These data were obtained from the NASA Langley Research Center (LaRC) POWER Project funded through the NASA Earth Science/Applied Science Program.*
