"""End-to-end tests on REAL recorded samples. Skipped until you run
`skillmatch collect` once and then `skillmatch record-fixtures`."""

from __future__ import annotations

import pytest

from pipelines.collectors.registry import ALL_COLLECTORS
from tests.conftest import load_fixture


@pytest.mark.parametrize("key", list(ALL_COLLECTORS))
def test_parser_on_recorded_sample(key: str) -> None:
    items = load_fixture(key)
    if items is None:
        pytest.skip(f"no recorded fixture for {key}")
    parsed = ALL_COLLECTORS[key]().parse_all(items)
    assert parsed, "parser returned nothing for a real sample"
    for p in parsed:
        assert p.source_job_id and p.title and p.url.startswith("http")


def test_full_pipeline_on_recorded_samples() -> None:
    from datetime import UTC, date, datetime

    from core.db import get_sessionmaker
    from core.models import Snapshot
    from ml.corpus import build_artifacts
    from pipelines.collect import ensure_source, ingest
    from pipelines.process import process

    available = {k: load_fixture(k) for k in ALL_COLLECTORS}
    available = {k: v for k, v in available.items() if v}
    if not available:
        pytest.skip("no recorded fixtures")
    with get_sessionmaker()() as s:
        for key, items in available.items():
            c = ALL_COLLECTORS[key]()
            src = ensure_source(s, c, True)
            snap = Snapshot(
                source_id=src.id,
                snapshot_date=date(2000, 1, 1),
                raw_path="fixture",
                content_hash="fixture",
            )
            s.add(snap)
            s.flush()
            ingest(s, src, c, items, snap, datetime.now(UTC))
        report = process(s)
        s.commit()
        assert report["rows"]["total_collected"] > 0
        manifest = build_artifacts(s)
        assert manifest["n_jobs_indexed"] >= 0
