"""Collection orchestration.

For each enabled source:
  1. If today's snapshot file already exists, reuse it (idempotent; no network call)
     unless `force=True`. Otherwise fetch from the API and write
     data/raw/<source>/<YYYY-MM-DD>.json.gz.
  2. Parse items and upsert into `jobs` (unique on source + source_job_id).
  3. Record which jobs were present in this snapshot (`snapshot_jobs`).
  4. Mark jobs that dropped out of the feed as removed (only for full-feed sources and
     only when the fetch returned results, so an outage never wipes the table).
  5. Write a `runs` row; a run with zero jobs is flagged for monitoring.
"""

from __future__ import annotations

import gzip
import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from core.config import get_settings
from core.logging import get_logger
from core.models import Job, Run, Snapshot, SnapshotJob, Source
from pipelines.collectors.base import Collector, ParsedJob
from pipelines.collectors.http import PoliteClient
from pipelines.collectors.registry import get_collector

log = get_logger(__name__)


@dataclass
class RunResult:
    source: str
    status: str
    fetched: int = 0
    new: int = 0
    updated: int = 0
    removed: int = 0
    message: str = ""
    from_cache: bool = False


def utcnow() -> datetime:
    return datetime.now(UTC)


def ensure_source(session: Session, collector: Collector, enabled: bool) -> Source:
    info = collector.info
    src = session.scalar(select(Source).where(Source.key == info.key))
    if src is None:
        src = Source(
            key=info.key,
            name=info.name,
            homepage=info.homepage,
            terms_url=info.terms_url,
            attribution=info.attribution,
            enabled=enabled,
        )
        session.add(src)
        session.flush()
    else:
        src.name, src.homepage = info.name, info.homepage
        src.terms_url, src.attribution, src.enabled = info.terms_url, info.attribution, enabled
    return src


def snapshot_path(source_key: str, day: date) -> Path:
    return get_settings().raw_dir / source_key / f"{day.isoformat()}.json.gz"


def write_snapshot(path: Path, items: list[dict[str, Any]]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(items, ensure_ascii=False, sort_keys=True).encode("utf-8")
    with gzip.open(path, "wb") as fh:
        fh.write(payload)
    return hashlib.sha256(payload).hexdigest()


def read_snapshot(path: Path) -> tuple[list[dict[str, Any]], str]:
    with gzip.open(path, "rb") as fh:
        payload = fh.read()
    return json.loads(payload), hashlib.sha256(payload).hexdigest()


def _payload_hash(p: ParsedJob) -> str:
    blob = json.dumps(
        [p.title, p.company, p.location, p.description_html, p.salary_min, p.salary_max, p.tags],
        default=str,
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def ingest(
    session: Session,
    source: Source,
    collector: Collector,
    items: list[dict[str, Any]],
    snapshot: Snapshot,
    now: datetime,
) -> tuple[int, int, int, int]:
    parsed = collector.parse_all(items)
    existing = {
        j.source_job_id: j for j in session.scalars(select(Job).where(Job.source_id == source.id))
    }
    new = updated = 0
    present_ids: list[int] = []
    for p in parsed:
        h = _payload_hash(p)
        job = existing.get(p.source_job_id)
        if job is None:
            job = Job(
                source_id=source.id,
                source_job_id=p.source_job_id,
                first_seen=now,
                last_seen=now,
                url=p.url,
                title=p.title[:512],
            )
            session.add(job)
            new += 1
        elif job.raw_payload_hash != h:
            updated += 1
        if job.raw_payload_hash != h:
            job.url, job.title = p.url, p.title[:512]
            job.company = (p.company or None) and p.company[:256]
            job.location_raw = (p.location or None) and p.location[:512]
            job.tags, job.posted_at = p.tags, p.posted_at
            job.raw_text, job.raw_salary = p.description_html, p.salary_raw
            job.salary_min, job.salary_max = p.salary_min, p.salary_max
            job.salary_currency, job.salary_period = p.salary_currency, p.salary_period
            job.raw_payload_hash = h
            job.processed_at = None  # needs re-processing
        job.last_seen = now
        if job.removed:
            job.removed, job.removed_at = False, None
        session.flush()
        present_ids.append(job.id)

    session.query(SnapshotJob).filter(SnapshotJob.snapshot_id == snapshot.id).delete()
    session.add_all(SnapshotJob(snapshot_id=snapshot.id, job_id=i) for i in set(present_ids))

    removed = 0
    if collector.supports_removal_tracking and present_ids:
        res = session.execute(
            update(Job)
            .where(Job.source_id == source.id, Job.removed.is_(False), Job.id.not_in(present_ids))
            .values(removed=True, removed_at=now)
        )
        removed = getattr(res, "rowcount", 0) or 0
    return len(parsed), new, updated, removed


def collect_source(
    session: Session, key: str, force: bool = False, day: date | None = None
) -> RunResult:
    settings = get_settings()
    collector = get_collector(key)
    enabled = key in settings.enabled_source_keys
    source = ensure_source(session, collector, enabled)
    now = utcnow()
    day = day or now.date()
    run = Run(source_id=source.id, started_at=now, status="running")
    session.add(run)
    session.flush()

    ok, reason = collector.is_configured()
    if not enabled or not ok:
        run.status, run.finished_at = "skipped", utcnow()
        run.message = reason or "source not in ENABLED_SOURCES"
        return RunResult(key, "skipped", message=run.message)

    path = snapshot_path(key, day)
    from_cache = path.exists() and not force
    try:
        if from_cache:
            items, digest = read_snapshot(path)
        else:
            with PoliteClient() as client:
                items = collector.fetch_raw(client)
            digest = write_snapshot(path, items)
        snap = session.scalar(
            select(Snapshot).where(Snapshot.source_id == source.id, Snapshot.snapshot_date == day)
        )
        if snap is None:
            snap = Snapshot(
                source_id=source.id, snapshot_date=day, raw_path=str(path), content_hash=digest
            )
            session.add(snap)
        snap.run_id, snap.item_count, snap.content_hash = run.id, len(items), digest
        session.flush()
        fetched, new, upd, rem = ingest(session, source, collector, items, snap, now)
        run.jobs_fetched, run.jobs_new, run.jobs_updated, run.jobs_removed = fetched, new, upd, rem
        run.zero_result_flag = fetched == 0
        run.status = "ok"
        run.message = ("reused today's snapshot" if from_cache else "fetched") + (
            "; WARNING: zero jobs parsed" if fetched == 0 else ""
        )
        if fetched == 0:
            log.warning("Source %s returned zero jobs. Check the API or parser.", key)
    except Exception as exc:  # recorded for monitoring, never swallowed silently
        log.error("Collection failed for %s: %s", key, exc)
        session.rollback()  # discard partial ingest; keep a clean failed-run record
        source = ensure_source(session, collector, enabled)
        run = Run(
            source_id=source.id,
            started_at=now,
            status="failed",
            message=f"{type(exc).__name__}: {exc}"[:2000],
            zero_result_flag=True,
        )
        session.add(run)
    run.finished_at = utcnow()
    return RunResult(
        key,
        run.status,
        run.jobs_fetched,
        run.jobs_new,
        run.jobs_updated,
        run.jobs_removed,
        run.message or "",
        from_cache,
    )


def collect_all(
    session_factory: Any, sources: list[str] | None = None, force: bool = False
) -> list[RunResult]:
    from pipelines.collectors.registry import ALL_COLLECTORS

    keys = sources or list(ALL_COLLECTORS)
    results = []
    for key in keys:
        with session_factory() as session:
            res = collect_source(session, key, force=force)
            session.commit()
        results.append(res)
    return results
