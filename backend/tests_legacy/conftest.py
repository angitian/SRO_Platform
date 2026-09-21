# -*- coding: utf-8 -*-
"""Legacy / archived tests — NOT part of the main suite.

`pytest tests/` never collects this directory. These tests cover either the
archived Phase-3 agent system (core_system/, which production never imports)
or Phase-2/3 "generated" tests that assert hardcoded values without testing
real code. They are kept for reference only.

To run them manually (optional):
    cd backend
    python -m pytest tests_legacy/ -p no:warnings

This conftest bootstraps sys.path so the archived imports (core_system.*,
plugins.kru.*) resolve the same way they did under tests/.
"""
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
