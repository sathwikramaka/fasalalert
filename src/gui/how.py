# How the score works, the team and the data
import streamlit as st

st.title("How the score works")
st.markdown("""
A crop is stressed when the weather is far from what is normal for its district at that time of year,
and more so at sensitive stages such as flowering.

1. **Recent weather.** Average temperature, total rainfall and average humidity over the last 30 days,
   and each day's highest temperature and average humidity, at the centre of every district, from NASA POWER.
2. **Compare with normal.** Each is compared with the 2001–2025 normal for the same days at the same point,
   from the same source.
3. **Find the crop's stage.** The crop calendar gives which crops a district grows and when they are sown
   and harvested, so each crop's stage this month: sowing, vegetative, flowering, grain filling or harvest.
4. **Score from 0 to 10.** Heat counts the days whose highest temperature passed the crop's limit at its stage,
   such as 35 °C for wheat at grain filling, beyond the number in a normal year. Humid days count the same way
   against the crop's humidity limit, such as 75 % for wheat at grain filling. Rain is measured against the
   crop's rain thresholds; a dry month at harvest does not count, since rain is the harm then. Each part is
   weighted for the crop and stage.

```
CSS = [ w1 × max(0, hot days − normal hot days) / days
      + w2 × f(ΔRain) / Rain_threshold
      + w3 × max(0, humid days − normal humid days) / days ] × 10,   clamped to 0–10
```

| Score | Level | What to do |
|---|---|---|
| under 3 | Low | No action needed |
| 3 to 6 | Moderate | Watch the field; the advice names what to check |
| 6 and over | High | Act now; the advice names the main cause |

Weather is taken at one point per district on a grid about 50 km wide, and the crop calendar is mostly
one per state, so treat the map as a first look, not a field forecast.
""")

st.header("Team")
st.markdown("""
Python project, M.Sc. Agriculture Analytics (DAU, AAU and IIRS-ISRO), 2026.

- **Sathwik Ramaka**: the Streamlit app and the dashboard
- **Swathi A Patil**: the stress score and the crop data
- **Kadiri Yaswanthi**: the weather data
- **Himanshu Bhanja**: the maps and the advice
""")

st.header("Data")
st.markdown("""
Daily weather and the 2001–2025 normals from the [NASA POWER](https://power.larc.nasa.gov/) project;
crop calendar and stress thresholds compiled by the team from ICAR sources; district boundaries from GADM
(academic and non-commercial use); India's boundary and neighbouring land from
[Natural Earth](https://www.naturalearthdata.com/), India's point of view; satellite imagery © Esri.

[Source code on GitHub](https://github.com/sathwikramaka/fasalalert) ·
[the same map as a static page](https://sathwikramaka.github.io/fasalalert/), which opens instantly
""")
st.caption("These data were obtained from the NASA Langley Research Center (LaRC) POWER Project "
           "funded through the NASA Earth Science/Applied Science Program.")
