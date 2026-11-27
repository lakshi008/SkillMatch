from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from core.models import Job, Skill, Snapshot, Source
from ml.analytics import source_freshness
from ml.evaluation import load_results
from pipelines.skills.taxonomy import get_taxonomy
from pipelines.text import ROLE_FAMILY_LABELS, TECH_FAMILIES
from skillmatch_api.deps import get_db, get_state
from skillmatch_api.schemas import Health, Ready, Stats
from skillmatch_api.state import AppState

router = APIRouter(tags=["meta"])


@router.get("/health", response_model=Health, summary="Liveness probe")
def health() -> Health:
    return Health(status="ok")


@router.get("/ready", response_model=Ready, summary="Readiness: database reachable and index built")
def ready(db: Session = Depends(get_db), st: AppState = Depends(get_state)) -> Ready:
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    n = st.engine.corpus.n_jobs if st.engine.corpus else 0
    return Ready(
        status="ready" if db_ok and st.engine.ready else "degraded",
        database=db_ok,
        index_built=st.engine.ready,
        jobs_indexed=n,
    )


@router.get("/stats", response_model=Stats, summary="Real counts from the database")
def stats(db: Session = Depends(get_db), st: AppState = Depends(get_state)) -> Stats:
    total = db.scalar(select(func.count(Job.id))) or 0
    active_q = select(func.count(Job.id)).where(
        Job.removed.is_(False), Job.duplicate_of_id.is_(None)
    )
    active = db.scalar(active_q) or 0
    tech = db.scalar(active_q.where(Job.role_family.in_(TECH_FAMILIES))) or 0
    sources = (
        db.scalar(select(func.count(func.distinct(Job.source_id))).where(Job.removed.is_(False)))
        or 0
    )
    first = db.scalar(select(func.min(Snapshot.snapshot_date)))
    days = db.scalar(select(func.count(func.distinct(Snapshot.snapshot_date)))) or 0
    last = db.scalar(select(func.max(Job.last_seen)))
    skills = db.scalar(select(func.count(Skill.id))) or 0
    return Stats(
        jobs_total=total,
        jobs_active=active,
        jobs_tech_active=tech,
        jobs_indexed=st.engine.corpus.n_jobs if st.engine.corpus else 0,
        sources_active=sources,
        skills_tracked=skills,
        snapshot_days=days,
        first_snapshot=first.isoformat() if first else None,
        last_update=last.isoformat() if last else None,
    )


@router.get("/sources", summary="Data sources, attribution and freshness")
def sources(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    return source_freshness(db)


@router.get("/skills", summary="Taxonomy skills (for autocomplete)")
def skills() -> list[dict[str, Any]]:
    return [
        {"name": s.name, "category": s.category, "aliases": s.aliases}
        for s in get_taxonomy().skills
    ]


@router.get("/role-families", summary="Role families with their display labels")
def role_families(st: AppState = Depends(get_state)) -> list[dict[str, Any]]:
    counts = (st.analytics.get("overview") or {}).get("role_families", {})
    return [
        {"key": k, "label": ROLE_FAMILY_LABELS[k], "jobs": counts.get(k, 0)} for k in TECH_FAMILIES
    ]


@router.get("/evaluation", summary="Latest evaluation results (or 'not yet evaluated')")
def evaluation() -> dict[str, Any]:
    return load_results()


@router.get("/source-names", include_in_schema=False)
def source_names(db: Session = Depends(get_db)) -> list[dict[str, str]]:
    return [{"key": s.key, "name": s.name} for s in db.scalars(select(Source))]
