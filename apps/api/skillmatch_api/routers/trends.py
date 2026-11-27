from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from skillmatch_api.deps import get_state
from skillmatch_api.state import AppState

router = APIRouter(tags=["market analytics"])


def _section(st: AppState, key: str) -> Any:
    return st.analytics.get(key) or {}


@router.get("/trends/skills", summary="Share of jobs mentioning each top skill, per snapshot day")
def trend_skills(
    st: AppState = Depends(get_state), top: int = Query(10, ge=1, le=15)
) -> dict[str, Any]:
    t = _section(st, "trends")
    series = (t.get("series") or [])[:top]
    return {
        **t,
        "series": series,
        "notice": None
        if t.get("n_days", 0) >= 14
        else f"Only {t.get('n_days', 0)} day(s) of snapshots so far. Trends become meaningful "
        "after several weeks of daily collection.",
    }


@router.get("/trends/cooccurrence", summary="Skill co-occurrence graph (nodes, edges, lift)")
def trend_cooc(st: AppState = Depends(get_state)) -> dict[str, Any]:
    return _section(st, "cooccurrence") or {"nodes": [], "edges": []}


@router.get("/clusters", summary="Unsupervised role clusters with readable labels")
def clusters(st: AppState = Depends(get_state)) -> dict[str, Any]:
    return _section(st, "clusters") or {"status": "not_built", "clusters": [], "points": []}


@router.get("/analytics/overview", summary="Top skills, role families, seniority, sources")
def overview(st: AppState = Depends(get_state)) -> dict[str, Any]:
    return {**(_section(st, "overview")), "generated_at": st.analytics.get("generated_at")}


@router.get("/analytics/salary", summary="Stated salaries by currency and role family")
def salary(st: AppState = Depends(get_state)) -> dict[str, Any]:
    return _section(st, "salary") or {"n": 0, "by_currency": []}


@router.get("/analytics/breakdowns", summary="Companies, locations, remote share")
def breakdowns(st: AppState = Depends(get_state)) -> dict[str, Any]:
    return _section(st, "breakdowns")
