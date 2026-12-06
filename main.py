import os
import subprocess
import sys

app = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src", "gui", "app.py")
subprocess.run([sys.executable, "-m", "streamlit", "run", app])
