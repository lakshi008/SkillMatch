"""Arbeitnow job board API (https://www.arbeitnow.com/api/job-board-api).

DISABLED BY DEFAULT. Its API section asks for a link back and says permission can be
revoked, but the site's general licence forbids public display of its materials. That
conflict needs a human decision (see docs/DATA_SOURCES.md). To enable it after you decide,
add `arbeitnow` to ENABLED_SOURCES.
"""

from __future__ import annotations

from typing import Any

from pipelines.collectors.base import Collector, ParsedJob, SourceInfo
from pipelines.collectors.http import PoliteClient
from pipelines.collectors.util import parse_dt

API_URL = "https://www.arbeitnow.com/api/job-board-api"
MAX_PAGES = 5


class ArbeitnowCollector(Collector):
    info = SourceInfo(
        key="arbeitnow",
        name="Arbeitnow",
        homepage="https://www.arbeitnow.com",
        terms_url="https://www.arbeitnow.com/terms",
        attribution="Job data from Arbeitnow (arbeitnow.com).",
    )

    def fetch_raw(self, client: PoliteClient) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for page in range(1, MAX_PAGES + 1):
            data = client.get_json(API_URL, params={"page": page})
            batch = data.get("data", [])
            items.extend(batch)
            if not (data.get("links") or {}).get("next") or not batch:
                break
        return items

    def parse(self, item: dict[str, Any]) -> ParsedJob | None:
        if not item.get("slug"):
            return None
        loc = item.get("location") or None
        if item.get("remote"):
            loc = f"{loc} (Remote)" if loc else "Remote"
        return ParsedJob(
            source_job_id=str(item["slug"]),
            url=item.get("url") or f"https://www.arbeitnow.com/jobs/{item['slug']}",
            title=(item.get("title") or "").strip(),
            company=(item.get("company_name") or "").strip() or None,
            location=loc,
            tags=[str(t) for t in (item.get("tags") or []) + (item.get("job_types") or [])],
            posted_at=parse_dt(item.get("created_at")),
            description_html=item.get("description"),
        )
