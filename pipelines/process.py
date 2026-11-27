"""Cleaning + skill extraction + deduplication, then a data quality report.

Idempotent: only jobs whose `processed_at` is NULL (new or changed payloads) are cleaned
and re-extracted; deduplication is recomputed over all jobs every run because a new
posting can be a duplicate of an old one.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from rapidfuzz import fuzz
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from core.config import get_settings
from core.logging import get_logger
from core.models import Job, JobSkill, Source
from pipelines.salary import parse_salary_text, to_yearly
from pipelines.skills.extract import DictionaryExtractor, LinkedExtractor, Linker
from pipelines.skills.taxonomy import get_taxonomy, sync_skills_table
from pipelines.text import (
    BOILERPLATE_PATTERNS,
    classify_role_family,
    detect_seniority,
    html_to_text,
    normalize_company,
    normalize_location,
    normalize_title,
)

log = get_logger(__name__)


@dataclass
class ProcessStats:
    processed: int = 0
    html_stripped: int = 0
    boilerplate_jobs: int = 0
    raw_chars: int = 0
    clean_chars: int = 0
    salary_structured: int = 0
    salary_parsed_text: int = 0
    missing: Counter = field(default_factory=Counter)
    zero_skill_jobs: int = 0
    duplicate_groups: int = 0
    duplicate_rows: int = 0


def build_extractors() -> tuple[DictionaryExtractor, LinkedExtractor]:
    s = get_settings()
    d = DictionaryExtractor()
    linker = Linker(use_embeddings=s.use_embeddings, model_name=s.embedding_model)
    log.info("Skill linker backend: %s", linker.backend)
    return d, LinkedExtractor(d, linker)


def clean_job(job: Job, stats: ProcessStats) -> None:
    raw = job.raw_text or ""
    if "<" in raw and ">" in raw:
        stats.html_stripped += 1
    if any(re.search(p, raw, re.I | re.M) for p in BOILERPLATE_PATTERNS):
        stats.boilerplate_jobs += 1
    job.cleaned_text = html_to_text(raw)
    stats.raw_chars += len(raw)
    stats.clean_chars += len(job.cleaned_text)
    job.title_normalized = normalize_title(job.title)
    job.company_normalized = normalize_company(job.company)
    job.location_normalized, job.is_remote = normalize_location(job.location_raw)
    job.seniority = detect_seniority(job.title)
    job.role_family = classify_role_family(job.title)
    for fld in ("company", "location_raw", "posted_at"):
        if not getattr(job, fld):
            stats.missing[fld] += 1
    if not job.cleaned_text:
        stats.missing["description"] += 1

    if job.salary_min or job.salary_max:
        stats.salary_structured += 1
    else:
        sal = parse_salary_text(job.cleaned_text, header_line=job.raw_salary)
        if sal:
            job.salary_min, job.salary_max = sal.min, sal.max
            job.salary_currency, job.salary_period = sal.currency, sal.period
            stats.salary_parsed_text += 1
    job.salary_yearly_min = to_yearly(job.salary_min, job.salary_period)
    job.salary_yearly_max = to_yearly(job.salary_max, job.salary_period)


def extract_job_skills(
    session: Session,
    job: Job,
    skill_ids: dict[str, int],
    extractors: tuple[DictionaryExtractor, LinkedExtractor],
    stats: ProcessStats,
) -> None:
    session.execute(delete(JobSkill).where(JobSkill.job_id == job.id))
    text = f"{job.title}\n{job.cleaned_text or ''}"
    tags = list(job.tags or [])
    total = 0
    for extractor in extractors:
        for e in extractor.extract(text, tags):
            if e.skill in skill_ids:
                session.add(
                    JobSkill(
                        job_id=job.id,
                        skill_id=skill_ids[e.skill],
                        method=extractor.method,
                        required=e.required,
                        confidence=e.confidence,
                    )
                )
                total += 1
    if total == 0:
        stats.zero_skill_jobs += 1


class _UF:
    def __init__(self) -> None:
        self.p: dict[int, int] = {}

    def find(self, x: int) -> int:
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a: int, b: int) -> None:
        self.p[self.find(a)] = self.find(b)


def deduplicate(session: Session, stats: ProcessStats) -> None:
    """Fuzzy duplicate detection on company + title + description start.

    Blocking on the first 4 characters of the normalised company keeps it near-linear.
    Thresholds (company >= 90, title >= 90, description >= 80 when both have >= 200 chars)
    were chosen to be conservative: a missed duplicate is less harmful than merging two
    different roles. Recomputed from scratch every run.
    """
    jobs = list(session.scalars(select(Job)))
    for j in jobs:
        j.duplicate_of_id = None
    blocks: dict[str, list[Job]] = defaultdict(list)
    for j in jobs:
        if j.company_normalized and j.title_normalized:  # both str below
            blocks[j.company_normalized[:4]].append(j)
    uf = _UF()
    for group in blocks.values():
        for i in range(len(group)):
            a = group[i]
            for b in group[i + 1 :]:
                if (
                    fuzz.token_set_ratio(a.company_normalized or "", b.company_normalized or "")
                    < 90
                ):
                    continue
                if fuzz.token_sort_ratio(a.title_normalized or "", b.title_normalized or "") < 90:
                    continue
                ta, tb = (a.cleaned_text or "")[:1000], (b.cleaned_text or "")[:1000]
                if len(ta) >= 200 and len(tb) >= 200 and fuzz.token_set_ratio(ta, tb) < 80:
                    continue
                uf.union(a.id, b.id)
    groups: dict[int, list[Job]] = defaultdict(list)
    for j in jobs:
        if j.id in uf.p:
            groups[uf.find(j.id)].append(j)
    for members in groups.values():
        if len(members) < 2:
            continue
        canonical = max(
            members, key=lambda j: (len(j.cleaned_text or ""), -j.first_seen.timestamp())
        )
        stats.duplicate_groups += 1
        for m in members:
            if m.id != canonical.id:
                m.duplicate_of_id = canonical.id
                stats.duplicate_rows += 1


def process(session: Session, reprocess_all: bool = False) -> dict[str, Any]:
    skill_ids = sync_skills_table(session, get_taxonomy())
    q = select(Job)
    if not reprocess_all:
        q = q.where(Job.processed_at.is_(None))
    todo = list(session.scalars(q))
    stats = ProcessStats()
    extractors = build_extractors() if todo else None
    now = datetime.now(UTC)
    for i, job in enumerate(todo, 1):
        clean_job(job, stats)
        if extractors:
            extract_job_skills(session, job, skill_ids, extractors, stats)
        job.processed_at = now
        stats.processed += 1
        if i % 200 == 0:
            session.flush()
            log.info("processed %d/%d", i, len(todo))
    session.flush()
    deduplicate(session, stats)
    session.flush()
    report = quality_report(session, stats)
    return report


def quality_report(session: Session, stats: ProcessStats) -> dict[str, Any]:
    jobs = list(session.scalars(select(Job)))
    sources = {s.id: s.key for s in session.scalars(select(Source))}
    total = len(jobs)
    canonical = [j for j in jobs if j.duplicate_of_id is None]
    active = [j for j in canonical if not j.removed]
    tech = [j for j in active if j.role_family and j.role_family != "other"]
    report: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "this_run": {
            "jobs_processed": stats.processed,
            "html_stripped": stats.html_stripped,
            "jobs_with_boilerplate_removed": stats.boilerplate_jobs,
            "avg_chars_raw": round(stats.raw_chars / stats.processed) if stats.processed else None,
            "avg_chars_clean": round(stats.clean_chars / stats.processed)
            if stats.processed
            else None,
            "salary_from_source_fields": stats.salary_structured,
            "salary_parsed_from_text": stats.salary_parsed_text,
            "missing_fields": dict(stats.missing),
            "jobs_with_zero_skills": stats.zero_skill_jobs,
        },
        "rows": {
            "total_collected": total,
            "after_dedup": len(canonical),
            "after_removing_dropped_from_feed": len(active),
            "after_tech_filter": len(tech),
        },
        "duplicates": {"groups": stats.duplicate_groups, "rows_marked": stats.duplicate_rows},
        "by_source": dict(Counter(sources[j.source_id] for j in jobs)),
        "role_families": dict(Counter(j.role_family or "unprocessed" for j in active)),
    }
    out = get_settings().reports_dir
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y-%m-%d")
    (out / f"quality_{stamp}.json").write_text(json.dumps(report, indent=2))
    (out / f"quality_{stamp}.md").write_text(render_quality_md(report))
    return report


def render_quality_md(r: dict[str, Any]) -> str:
    lines = [
        f"# Data quality report ({r['generated_at'][:10]})",
        "",
        "Generated by `skillmatch process` from the real collected data.",
        "",
        "## Rows before and after",
        "",
        "| Stage | Rows |",
        "|---|---|",
    ]
    lines += [f"| {k.replace('_', ' ')} | {v} |" for k, v in r["rows"].items()]
    lines += ["", "## What this run fixed", "", "| Check | Count |", "|---|---|"]
    for k, v in r["this_run"].items():
        if not isinstance(v, dict):
            lines.append(f"| {k.replace('_', ' ')} | {v if v is not None else 'n/a'} |")
    lines += [
        "",
        "Missing fields (left empty, never guessed): "
        + (", ".join(f"{k}: {v}" for k, v in r["this_run"]["missing_fields"].items()) or "none"),
        "",
        f"Duplicates: {r['duplicates']['groups']} groups, "
        f"{r['duplicates']['rows_marked']} rows pointed at a canonical posting.",
        "",
        "## By source",
        "",
        "| Source | Rows |",
        "|---|---|",
    ]
    lines += [f"| {k} | {v} |" for k, v in r["by_source"].items()]
    return "\n".join(lines) + "\n"
