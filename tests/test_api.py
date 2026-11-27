"""Endpoint tests on an empty database: every endpoint must respond sensibly with no data,
and must never invent numbers."""

from __future__ import annotations

import io

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client() -> TestClient:
    from skillmatch_api.main import create_app

    with TestClient(create_app()) as c:
        yield c


def test_health(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}


def test_ready_reports_degraded_without_index(client: TestClient) -> None:
    r = client.get("/ready").json()
    assert r["database"] is True and r["index_built"] is False and r["status"] == "degraded"


def test_stats_are_real_zeros(client: TestClient) -> None:
    s = client.get("/stats").json()
    assert s["jobs_total"] == 0 and s["jobs_indexed"] == 0 and s["last_update"] is None


def test_jobs_empty_page(client: TestClient) -> None:
    r = client.get("/jobs", params={"q": "python", "page_size": 5}).json()
    assert r == {"items": [], "total": 0, "page": 1, "page_size": 5}


def test_jobs_validation(client: TestClient) -> None:
    assert client.get("/jobs", params={"page_size": 1000}).status_code == 422
    assert client.get("/jobs", params={"sort": "random"}).status_code == 422


def test_job_404(client: TestClient) -> None:
    assert client.get("/jobs/999999").status_code == 404


def test_match_requires_input(client: TestClient) -> None:
    assert client.post("/match", data={"skills": ""}).status_code == 422


def test_match_with_skills_and_no_index(client: TestClient) -> None:
    r = client.post("/match", data={"skills": "python, pytorch, made-up-skill"})
    assert r.status_code == 200
    body = r.json()
    assert body["profile_skills"] == ["PyTorch", "Python"]
    assert body["unrecognised_skills"] == ["made-up-skill"]
    assert body["results"] == [] and "pipeline" in body["notice"]


def test_match_rejects_bad_file(client: TestClient) -> None:
    files = {"file": ("resume.txt", io.BytesIO(b"plain text"), "text/plain")}
    r = client.post("/match", files=files, data={"skills": "python"})
    assert r.status_code == 422


def test_match_reads_docx_in_memory(client: TestClient) -> None:
    from docx import Document

    buf = io.BytesIO()
    doc = Document()
    doc.add_paragraph("Skills: Python, Docker, Kubernetes")
    doc.save(buf)
    files = {
        "file": (
            "cv.docx",
            io.BytesIO(buf.getvalue()),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    }
    r = client.post("/match", files=files)
    assert r.status_code == 200
    assert {"Python", "Docker", "Kubernetes"} <= set(r.json()["profile_skills"])


def test_skill_gap_empty(client: TestClient) -> None:
    r = client.post("/skill-gap", json={"skills": ["Python"], "role_family": "data_science"})
    assert r.status_code == 200 and r.json()["jobs_considered"] == 0


def test_skill_gap_validation(client: TestClient) -> None:
    assert client.post("/skill-gap", json={"skills": [], "role_family": "nope"}).status_code == 422
    assert client.post("/skill-gap", json={"skills": [], "threshold": 5}).status_code == 422


def test_trends_and_analytics_empty(client: TestClient) -> None:
    t = client.get("/trends/skills").json()
    assert t["series"] == [] and "day" in t["notice"]
    assert client.get("/trends/cooccurrence").json()["edges"] == []
    assert client.get("/clusters").json()["clusters"] == []
    assert client.get("/analytics/salary").json()["by_currency"] == []


def test_sources_and_meta(client: TestClient) -> None:
    assert client.get("/sources").status_code == 200
    assert len(client.get("/skills").json()) > 150
    fams = client.get("/role-families").json()
    assert all(f["jobs"] == 0 for f in fams)


def test_evaluation_not_yet_evaluated(client: TestClient) -> None:
    e = client.get("/evaluation").json()
    assert e["skills"]["status"] == "not yet evaluated"
    assert e["matching"]["status"] == "not yet evaluated"


def test_openapi(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    for p in (
        "/health",
        "/stats",
        "/jobs",
        "/jobs/{job_id}",
        "/match",
        "/skill-gap",
        "/trends/skills",
        "/trends/cooccurrence",
        "/clusters",
        "/sources",
    ):
        assert p in paths


def test_artifact_bundle_roundtrip(tmp_path) -> None:  # type: ignore[no-untyped-def]
    """Build real (empty-DB) artifacts, publish them to Postgres/SQLite, pull them back."""
    from core.db import get_sessionmaker
    from ml.bundle import publish, pull
    from ml.corpus import build_artifacts

    src, dest = tmp_path / "built", tmp_path / "pulled"
    with get_sessionmaker()() as s:
        build_artifacts(s, out_dir=src)
        info = publish(s, src)
        s.commit()
        assert info["size_bytes"] > 0
        manifest = pull(s, dest)
    assert manifest is not None
    assert sorted(p.name for p in dest.iterdir() if p.name != "bundle_id.txt") == sorted(
        p.name for p in src.iterdir() if p.name != "evaluation.json"
    )


def test_api_pulls_newer_bundle(tmp_path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from skillmatch_api.state import AppState, _pull_newer_bundle

    from core.config import get_settings
    from core.db import get_sessionmaker
    from ml.bundle import local_bundle_id, publish
    from ml.corpus import build_artifacts
    from ml.matching import MatchEngine

    settings = get_settings()
    monkeypatch.setattr(settings, "pull_artifacts_on_start", True)
    monkeypatch.setattr(settings, "artifact_check_seconds", 0)
    with get_sessionmaker()() as s:
        build_artifacts(s, out_dir=tmp_path / "b")
        publish(s, tmp_path / "b")
        s.commit()
    st = AppState(engine=MatchEngine(tmp_path / "none"))
    _pull_newer_bundle(st)
    assert local_bundle_id() is not None
