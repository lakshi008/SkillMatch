"""Jobicy public Jobs API (https://jobicy.com/api/jobs).

Terms (https://jobicy.com/jobs-rss-feed, "Fair use"): free for products incl. commercial,
credit Jobicy as the source, keep apply links pointing to the Jobicy listing, start an
automated pass no more than once per hour, follow Retry-After on 429. Storage and derived
AI outputs (skills, match scores) are explicitly allowed.
The feed covers postings from the last 7 days and is paged with `nextCursor`.
"""

from __future__ import annotations

from typing import Any

from core.config import get_settings
from pipelines.collectors.base import Collector, ParsedJob, SourceInfo
from pipelines.collectors.http import PoliteClient
from pipelines.collectors.util import parse_dt, positive_or_none

API_URL = "https://jobicy.com/api/jobs"
MAX_PAGES = 20  # safety stop; at 100/page this covers a full 7-day window comfortably

PERIOD_MAP = {
    "yearly": "year",
    "monthly": "month",
    "weekly": "week",
    "hourly": "hour",
    "daily": "day",
}


class JobicyCollector(Collector):
    info = SourceInfo(
        key="jobicy",
        name="Jobicy",
        homepage="https://jobicy.com",
        terms_url="https://jobicy.com/jobs-rss-feed",
        attribution="Remote job listings courtesy of Jobicy (jobicy.com). Apply on Jobicy.",
    )

    def fetch_raw(self, client: PoliteClient) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"count": 100}
        industries = get_settings().jobicy_industries.strip()
        if industries:
            params["industry"] = industries
        items: list[dict[str, Any]] = []
        cursor: str | None = None
        for _ in range(MAX_PAGES):
            if cursor:
                params["cursor"] = cursor
            data = client.get_json(API_URL, params=params)
            items.extend(j for j in data.get("jobs", []) if isinstance(j, dict))
            cursor = data.get("nextCursor")
            if not cursor:
                break
        return items

    def parse(self, item: dict[str, Any]) -> ParsedJob | None:
        if not item.get("id"):
            return None
        tags = [str(t) for t in (item.get("jobIndustry") or [])]
        tags += [str(t) for t in (item.get("jobType") or [])]
        if item.get("jobLevel"):
            tags.append(str(item["jobLevel"]))
        sal_min = positive_or_none(item.get("salaryMin"))
        sal_max = positive_or_none(item.get("salaryMax"))
        period = PERIOD_MAP.get(str(item.get("salaryPeriod") or "").lower())
        return ParsedJob(
            source_job_id=str(item["id"]),
            url=item["url"],
            title=(item.get("jobTitle") or "").strip(),
            company=(item.get("companyName") or "").strip() or None,
            location=(item.get("jobGeo") or "").strip() or None,
            tags=tags,
            posted_at=parse_dt(item.get("pubDate")),
            description_html=item.get("jobDescription") or item.get("jobExcerpt"),
            salary_min=sal_min,
            salary_max=sal_max,
            salary_currency=(item.get("salaryCurrency") or None) if (sal_min or sal_max) else None,
            salary_period=period if (sal_min or sal_max) else None,
        )
