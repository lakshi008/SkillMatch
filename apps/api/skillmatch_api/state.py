"""Models, indexes and analytics are loaded once and shared across requests.

If `skillmatch build` writes new artifacts while the API is running, the next request
notices the newer manifest and reloads, so no restart is needed after the daily pipeline.
"""

from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass, field
from typing import Any

from core.config import get_settings
from core.logging import get_logger
from ml.matching import MatchEngine
from pipelines.skills.extract import DictionaryExtractor, LinkedExtractor, Linker

log = get_logger(__name__)


@dataclass
class AppState:
    engine: MatchEngine
    analytics: dict[str, Any] = field(default_factory=dict)
    extractor: LinkedExtractor | None = None
    manifest_mtime: float = 0.0
    last_bundle_check: float = 0.0
    lock: threading.Lock = field(default_factory=threading.Lock)


def _manifest_mtime() -> float:
    p = get_settings().artifacts_dir / "manifest.json"
    return p.stat().st_mtime if p.exists() else 0.0


def _load_analytics() -> dict[str, Any]:
    p = get_settings().artifacts_dir / "analytics.json"
    return json.loads(p.read_text()) if p.exists() else {}


def load_state() -> AppState:
    s = get_settings()
    d = DictionaryExtractor()
    extractor = LinkedExtractor(
        d, Linker(use_embeddings=s.use_embeddings, model_name=s.embedding_model)
    )
    st = AppState(
        engine=MatchEngine(),
        analytics=_load_analytics(),
        extractor=extractor,
        manifest_mtime=_manifest_mtime(),
    )
    log.info(
        "API state loaded: %s jobs indexed, methods=%s",
        st.engine.corpus.n_jobs if st.engine.corpus else 0,
        st.engine.available_methods(),
    )
    return st


def _pull_newer_bundle(st: AppState) -> None:
    """At most every ARTIFACT_CHECK_SECONDS: if Postgres has a newer bundle, pull it."""
    s = get_settings()
    now = time.monotonic()
    if not s.pull_artifacts_on_start or now - st.last_bundle_check < s.artifact_check_seconds:
        return
    st.last_bundle_check = now
    from core.db import get_sessionmaker
    from ml.bundle import latest_bundle_id, local_bundle_id, pull

    try:
        with get_sessionmaker()() as session:
            newest = latest_bundle_id(session)
            if newest is not None and newest != local_bundle_id():
                with st.lock:
                    pull(session)
    except Exception as exc:  # never fail a user request over a background refresh
        log.warning("Artifact refresh failed: %s", exc)


def refresh_if_stale(st: AppState) -> None:
    _pull_newer_bundle(st)
    m = _manifest_mtime()
    if m and m != st.manifest_mtime:
        with st.lock:
            if m != st.manifest_mtime:
                st.engine = MatchEngine()
                st.analytics = _load_analytics()
                st.manifest_mtime = m
                log.info("Reloaded artifacts after rebuild")
