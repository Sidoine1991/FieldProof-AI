"""Behaviour: isolate pytest DB settings across modules.
Module under test: app.config.reload_settings + app.db.rebind_engine.
Existing tests: test_auth, test_finance, test_fielddata, test_phase4, test_orgintel
(none shared conftest before). User: « on a installer des agent claude… si les agents cursor echoe » + plan P0.
"""

from __future__ import annotations

import os

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("JWT_SECRET", "test-secret-conftest")
os.environ.setdefault("BOOTSTRAP_DEMO_ADMIN", "true")


def pytest_configure() -> None:
    os.environ.setdefault("APP_ENV", "test")
