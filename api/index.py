"""Vercel entry point: runs the FastAPI backend as a Python function.

vercel.json sends /cases and /voice requests here. The app is the same one
that runs locally (app/main.py).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import app  # noqa: E402,F401  (Vercel looks for `app`)
