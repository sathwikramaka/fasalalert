"""Every page of the Streamlit app runs, offline. Run from the repo root:
    python tests/test_app.py
"""
import os

from streamlit.testing.v1 import AppTest

app = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "gui", "app.py")
at = AppTest.from_file(app, default_timeout=120).run()
assert not at.exception, at.exception
assert at.radio[0].options[0] == "All crops in the field"     # India this month, the first page
assert len(at.metric) == 3 and len(at.table) == 1

at.switch_page("pick.py").run()
assert not at.exception, at.exception
assert "Punjab" in at.sidebar.selectbox[0].options
assert at.sidebar.radio[0].options == ["Sowing", "Vegetative", "Flowering", "Grain filling", "Harvest"]
assert at.sidebar.button[0].label == "🚀 Fetch & Analyse"

at.switch_page("how.py").run()
assert not at.exception, at.exception
print("App check passed: India this month, Pick districts and How the score works all run")
