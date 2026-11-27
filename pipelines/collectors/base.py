"""Common collector interface.

A collector does two separate things so that raw data can be replayed:
1. `fetch_raw()` calls the API and returns the list of raw items exactly as received
   (minus any personal fields we choose not to keep). This list is the daily snapshot.
2. `parse(item)` turns one raw item into a `ParsedJob`. Parsing never hits the network,
   so snapshots can be re-parsed after a parser fix.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, ClassVar

from pipelines.collectors.http import PoliteClient


@dataclass
class ParsedJob:
    source_job_id: str
    url: str
    title: str
    company: str | None = None
    location: str | None = None
    tags: list[str] = field(default_factory=list)
    posted_at: datetime | None = None
    description_html: str | None = None
    salary_raw: str | None = None
    # Structured salary when the source provides it (never inferred here)
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    salary_period: str | None = None


@dataclass(frozen=True)
class SourceInfo:
    key: str
    name: str
    homepage: str
    terms_url: str
    attribution: str


class Collector(ABC):
    info: ClassVar[SourceInfo]
    # False when the feed is a query subset (absence then says nothing about removal)
    supports_removal_tracking: ClassVar[bool] = True

    def is_configured(self) -> tuple[bool, str]:
        """Return (ready, reason). Override when a source needs keys."""
        return True, ""

    @abstractmethod
    def fetch_raw(self, client: PoliteClient) -> list[dict[str, Any]]: ...

    @abstractmethod
    def parse(self, item: dict[str, Any]) -> ParsedJob | None: ...

    def parse_all(self, items: list[dict[str, Any]]) -> list[ParsedJob]:
        out: list[ParsedJob] = []
        seen: set[str] = set()
        for item in items:
            try:
                job = self.parse(item)
            except (KeyError, TypeError, ValueError):
                job = None
            if job and job.source_job_id not in seen and job.title and job.url:
                seen.add(job.source_job_id)
                out.append(job)
        return out
