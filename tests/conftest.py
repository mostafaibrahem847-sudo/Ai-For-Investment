"""Pytest setup for AI For Investment.

Status: test fixtures in use; pytest passing (2026-12-25).
"""

from __future__ import annotations

import sys
from pathlib import Path

CORE_SCRIPTS = Path(__file__).resolve().parents[1] / "core" / "scripts"
if str(CORE_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(CORE_SCRIPTS))
