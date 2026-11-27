from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from core.models import Job, JobSkill, Skill, Source
from ml.corpus import SKILL_METHOD
from pipelines.text import TECH_FAMILIES
from skillmatch_api.deps import get_db
from skillmatch_api.schemas import JobDetail, JobOut, JobPage, SkillOut

router = APIRouter(prefix="/jobs", tags=["jobs"])


def to_out(j: Job, detail: bool = False) -> JobOut | JobDetail:
    skills = sorted(
        {(js.skill.name, js.required) for js in j.skills if js.method == SKILL_METHOD},
        key=lambda x: (not x[1], x[0]),
    )
    data: dict[str, Any] = dict(
        id=j.id,
        title=j.title,
        company=j.company,
        url=j.url,
        source_key=j.source.key,
        source_name=j.source.name,
        source_attribution=j.source.attribution,
        location=j.location_normalized or j.location_raw,
        is_remote=j.is_remote,
        posted_at=j.posted_at.isoformat() if j.posted_at else None,
        first_seen=j.first_seen.isoformat() if j.first_seen else None,
        last_seen=j.last_seen.isoformat() if j.last_seen else None,
        removed=j.removed,
        role_family=j.role_family,
        seniority=j.seniority,
        salary_min=j.salary_min,
        salary_max=j.salary_max,
        salary_currency=j.salary_currency,
        salary_period=j.salary_period,
        skills=[SkillOut(name=n, required=r) for n, r in dict(skills).items()],
    )
    if detail:
        return JobDetail(**data, description=j.cleaned_text)
    return JobOut(**data)


@router.get("", response_model=JobPage, summary="Search, filter and paginate jobs")
def list_jobs(
    db: Session = Depends(get_db),
    q: str | None = Query(None, max_length=100, description="Search in title and company"),
    role_family: str | None = Query(None, max_length=40),
    source: str | None = Query(None, max_length=40),
    skill: list[str] | None = Query(None, description="Require all of these skills"),
    remote: bool | None = None,
    has_salary: bool | None = None,
    include_non_tech: bool = False,
    include_removed: bool = False,
    sort: Literal["newest", "oldest", "salary"] = "newest",
    page: int = Query(1, ge=1, le=10_000),
    page_size: int = Query(20, ge=1, le=100),
) -> JobPage:
    stmt = select(Job).where(Job.duplicate_of_id.is_(None))
    if not include_removed:
        stmt = stmt.where(Job.removed.is_(False))
    if not include_non_tech:
        stmt = stmt.where(Job.role_family.in_(TECH_FAMILIES))
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Job.title.ilike(like), Job.company.ilike(like)))
    if role_family:
        stmt = stmt.where(Job.role_family == role_family)
    if source:
        stmt = stmt.join(Source, Source.id == Job.source_id).where(Source.key == source)
    if remote is not None:
        stmt = stmt.where(Job.is_remote.is_(remote))
    if has_salary:
        stmt = stmt.where(or_(Job.salary_min.is_not(None), Job.salary_max.is_not(None)))
    for sk in skill or []:
        sub = (
            select(JobSkill.job_id)
            .join(Skill, Skill.id == JobSkill.skill_id)
            .where(Skill.name == sk, JobSkill.method == SKILL_METHOD)
        )
        stmt = stmt.where(Job.id.in_(sub))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    order: list[Any] = {
        "newest": [Job.posted_at.desc().nulls_last(), Job.id.desc()],
        "oldest": [Job.posted_at.asc().nulls_last(), Job.id.asc()],
        "salary": [Job.salary_yearly_max.desc().nulls_last(), Job.id.desc()],
    }[sort]
    rows = db.scalars(
        stmt.options(
            selectinload(Job.skills).selectinload(JobSkill.skill), selectinload(Job.source)
        )
        .order_by(*order)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return JobPage(items=[to_out(j) for j in rows], total=total, page=page, page_size=page_size)


@router.get("/{job_id}", response_model=JobDetail, summary="One job with its cleaned description")
def get_job(job_id: int, db: Session = Depends(get_db)) -> JobDetail:
    j = db.get(Job, job_id)
    if j is None:
        raise HTTPException(status_code=404, detail="Job not found")
    out = to_out(j, detail=True)
    assert isinstance(out, JobDetail)
    return out
