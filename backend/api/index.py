"""Vercel Python entrypoint — exposes the FastAPI app."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure backend/ is on sys.path when Vercel runs api/index.py
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from app.main import app  # noqa: E402, F401
