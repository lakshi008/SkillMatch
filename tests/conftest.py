"""Test setup.

Tests run against a throwaway SQLite database and a temp data dir. No job data is
fabricated: endpoint tests run on an empty database, unit tests exercise pure functions,
and end-to-end parser/pipeline tests only run when tests/fixtures/ contains tiny REAL
samples recorded with `skillmatch record-fixtures`.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session", autouse=True)
def _env(tmp_path_factory: pytest.TempPathFactory) -> None:
    d = tmp_path_factory.mktemp("sm")
    os.environ["DATABASE_URL"] = f"sqlite:///{d / 'test.db'}"
    os.environ["DATA_DIR"] = str(d / "data")
    os.environ["USE_EMBEDDINGS"] = "false"
    os.environ["ENABLED_SOURCES"] = "remoteok,jobicy,hn_whoishiring"
    from core.config import get_settings
    from core.db import get_engine

    get_settings.cache_clear()
    get_engine.cache_clear()
    from alembic.config import Config

    from alembic import command

    root = Path(__file__).resolve().parent.parent
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("script_location", str(root / "alembic"))
    cfg.set_main_option("sqlalchemy.url", os.environ["DATABASE_URL"])
    command.upgrade(cfg, "head")


def load_fixture(key: str) -> list[dict] | None:
    p = FIXTURES / f"{key}.json"
    if not p.exists():
        return None
    return json.loads(p.read_text())["items"]
