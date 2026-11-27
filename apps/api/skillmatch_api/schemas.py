from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class Health(BaseModel):
    status: str


class Ready(BaseModel):
    status: str
    database: bool
    index_built: bool
    jobs_indexed: int


class Stats(BaseModel):
    jobs_total: int = Field(description="All collected postings, including duplicates")
    jobs_active: int = Field(description="Canonical postings still present in their source feed")
    jobs_tech_active: int
    jobs_indexed: int
    sources_active: int
    skills_tracked: int
    snapshot_days: int
    first_snapshot: str | None
    last_update: str | None


class SkillOut(BaseModel):
    name: str
    required: bool


class JobOut(BaseModel):
    id: int
    title: str
    company: str | None
    url: str
    source_key: str
    source_name: str
    source_attribution: str
    location: str | None
    is_remote: bool | None
    posted_at: str | None
    first_seen: str | None
    last_seen: str | None
    removed: bool
    role_family: str | None
    seniority: str | None
    salary_min: float | None
    salary_max: float | None
    salary_currency: str | None
    salary_period: str | None
    skills: list[SkillOut]


class JobDetail(JobOut):
    description: str | None


class JobPage(BaseModel):
    items: list[JobOut]
    total: int
    page: int
    page_size: int


class MatchResult(BaseModel):
    job: dict[str, Any]
    match_percent: float
    rank_score: float
    method: str
    matched_skills: list[SkillOut]
    missing_skills: list[SkillOut]
    reasons: list[str]
    signals: dict[str, float]


class MatchResponse(BaseModel):
    profile_skills: list[str]
    unrecognised_skills: list[str]
    method: str
    available_methods: list[str]
    results: list[MatchResult]
    notice: str | None = None


class SkillGapRequest(BaseModel):
    skills: list[str] = Field(min_length=0, max_length=100)
    role_family: str | None = None
    threshold: float = Field(default=0.6, ge=0.3, le=1.0)


class SkillGapResponse(BaseModel):
    role_family: str | None
    threshold: float
    jobs_considered: int
    low_sample_warning: bool
    eligible_now: int
    marginal: list[dict[str, Any]]
    path: list[dict[str, Any]]
    unrecognised_skills: list[str] = []
