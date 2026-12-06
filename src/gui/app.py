# FasalAlert, the Streamlit app: India this month, pick districts, how the score works.
#     streamlit run src/gui/app.py      (or: python main.py)
import os
import sys

import streamlit as st

# Run from the project root, wherever streamlit was started
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, ROOT)
os.chdir(ROOT)

st.set_page_config(page_title="FasalAlert", page_icon="🌾", layout="wide")
st.navigation([
    st.Page("india.py", title="India this month", icon="🗺️", default=True),
    st.Page("pick.py", title="Pick districts", icon="🔍"),
    st.Page("how.py", title="How the score works", icon="📘"),
], position="top").run()
