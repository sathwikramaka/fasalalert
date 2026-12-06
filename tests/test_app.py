"""The Streamlit app starts and shows its sidebar, offline. Run from the repo root:
    python tests/test_app.py
"""
import os

from streamlit.testing.v1 import AppTest

app = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "gui", "app.py")
at = AppTest.from_file(app, default_timeout=120).run()
assert not at.exception, at.exception
assert "Punjab" in at.sidebar.selectbox[0].options
assert at.sidebar.radio[0].options == ["Sowing", "Vegetative", "Flowering", "Grain filling", "Harvest"]
assert at.sidebar.button[0].label == "🚀 Fetch & Analyse"
print("App check passed: it starts with", len(at.sidebar.selectbox[0].options), "states")
