"""Database schema.

Tables: sources, runs, snapshots, snapshot_jobs, jobs, skills, job_skills.

Design notes
- `jobs` is unique on (source_id, source_job_id) so collection is idempotent.
- `first_seen` / `last_seen` / `removed` track a posting's life across daily snapshots.
  `removed` means "no longer present in the source's feed"; most feeds only expose a
  recent window (Jobicy: 7 days), so absence is not proof the role closed.
- `snapshot_jobs` records which jobs were present in each daily snapshot. Skill demand
  over time is computed from it, so trends reflect real observations only.
- `duplicate_of_id` points cross-source duplicates at one canonical row.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    homepage: Mapped[str] = mapped_column(String(512), nullable=False)
    terms_url: Mapped[str] = mapped_column(String(512), nullable=False)
    attribution: Mapped[str] = mapped_column(Text, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    jobs: Mapped[list[Job]] = relationship(back_populates="source")


class Run(Base):
    """One collection attempt for one source. Doubles as the monitoring table."""

    __tablename__ = "runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(32), default="running")  # running|ok|failed|skipped
    jobs_fetched: Mapped[int] = mapped_column(Integer, default=0)
    jobs_new: Mapped[int] = mapped_column(Integer, default=0)
    jobs_updated: Mapped[int] = mapped_column(Integer, default=0)
    jobs_removed: Mapped[int] = mapped_column(Integer, default=0)
    zero_result_flag: Mapped[bool] = mapped_column(Boolean, default=False)
    message: Mapped[str | None] = mapped_column(Text)

    source: Mapped[Source] = relationship()


class Snapshot(Base):
    __tablename__ = "snapshots"
    __table_args__ = (UniqueConstraint("source_id", "snapshot_date", name="uq_snapshot_day"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), nullable=False)
    run_id: Mapped[int | None] = mapped_column(ForeignKey("runs.id"))
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False)
    raw_path: Mapped[str] = mapped_column(String(512), nullable=False)
    item_count: Mapped[int] = mapped_column(Integer, default=0)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SnapshotJob(Base):
    __tablename__ = "snapshot_jobs"

    snapshot_id: Mapped[int] = mapped_column(
        ForeignKey("snapshots.id", ondelete="CASCADE"), primary_key=True
    )
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), primary_key=True)


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        UniqueConstraint("source_id", "source_job_id", name="uq_source_job"),
        Index("ix_jobs_posted_at", "posted_at"),
        Index("ix_jobs_role_family", "role_family"),
        Index("ix_jobs_removed", "removed"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), nullable=False)
    source_job_id: Mapped[str] = mapped_column(String(128), nullable=False)
    url: Mapped[str] = mapped_column(String(1024), nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    company: Mapped[str | None] = mapped_column(String(256))
    location_raw: Mapped[str | None] = mapped_column(String(512))
    tags: Mapped[list | None] = mapped_column(JSON)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    removed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    raw_text: Mapped[str | None] = mapped_column(Text)
    raw_salary: Mapped[str | None] = mapped_column(String(256))
    raw_payload_hash: Mapped[str | None] = mapped_column(String(64))

    # Filled by the cleaning step
    cleaned_text: Mapped[str | None] = mapped_column(Text)
    title_normalized: Mapped[str | None] = mapped_column(String(512))
    company_normalized: Mapped[str | None] = mapped_column(String(256))
    location_normalized: Mapped[str | None] = mapped_column(String(256))
    is_remote: Mapped[bool | None] = mapped_column(Boolean)
    role_family: Mapped[str | None] = mapped_column(String(64))
    seniority: Mapped[str | None] = mapped_column(String(32))
    salary_min: Mapped[float | None] = mapped_column(Float)
    salary_max: Mapped[float | None] = mapped_column(Float)
    salary_currency: Mapped[str | None] = mapped_column(String(8))
    salary_period: Mapped[str | None] = mapped_column(String(16))
    salary_yearly_min: Mapped[float | None] = mapped_column(Float)
    salary_yearly_max: Mapped[float | None] = mapped_column(Float)
    duplicate_of_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id"))
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    source: Mapped[Source] = relationship(back_populates="jobs")
    skills: Mapped[list[JobSkill]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    aliases: Mapped[list | None] = mapped_column(JSON)


class JobSkill(Base):
    __tablename__ = "job_skills"
    __table_args__ = (Index("ix_job_skills_skill", "skill_id"),)

    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[int] = mapped_column(
        ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True
    )
    method: Mapped[str] = mapped_column(String(32), primary_key=True)  # dictionary|embedding
    required: Mapped[bool] = mapped_column(Boolean, default=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)

    job: Mapped[Job] = relationship(back_populates="skills")
    skill: Mapped[Skill] = relationship()


class ArtifactBundle(Base):
    """Built search indexes + analytics, stored in Postgres as one compressed tarball.

    Free container hosts have ephemeral disks, so the API pulls the newest bundle on
    startup instead of rebuilding (see `skillmatch publish-artifacts` / `pull-artifacts`).
    """

    __tablename__ = "artifact_bundles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    manifest: Mapped[dict | None] = mapped_column(JSON)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
