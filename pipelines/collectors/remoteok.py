"""Remote OK public API (https://remoteok.com/api).

Terms (sent as the first element of every response): link back to the job's Remote OK URL
with a normal followed link, name Remote OK as the source, and do not use the logo.
One request per run; the feed holds the most recent postings.
"""

from __future__ import annotations

from typing import Any

from pipelines.collectors.base import Collector, ParsedJob, SourceInfo
from pipelines.collectors.http import PoliteClient
from pipelines.collectors.util import parse_dt, positive_or_none

API_URL = "https://remoteok.com/api"


class RemoteOKCollector(Collector):
    info = SourceInfo(
        key="remoteok",
        name="Remote OK",
        homepage="https://remoteok.com",
        terms_url="https://remoteok.com/legal",
        attribution=(
            "Job data from Remote OK (remoteok.com). Each listing links to its page on Remote OK."
        ),
    )

    def fetch_raw(self, client: PoliteClient) -> list[dict[str, Any]]:
        data = client.get_json(API_URL)
        if not isinstance(data, list):
            return []
        # Element 0 is the legal notice; keep it in the snapshot for the audit trail.
        return [d for d in data if isinstance(d, dict)]

    def parse(self, item: dict[str, Any]) -> ParsedJob | None:
        if "legal" in item or not item.get("id"):
            return None
        sal_min = positive_or_none(item.get("salary_min"))  # 0 means "not disclosed"
        sal_max = positive_or_none(item.get("salary_max"))
        return ParsedJob(
            source_job_id=str(item["id"]),
            url=item.get("url") or f"https://remoteok.com/remote-jobs/{item['id']}",
            title=(item.get("position") or "").strip(),
            company=(item.get("company") or "").strip() or None,
            location=(item.get("location") or "").strip() or None,
            tags=[str(t) for t in item.get("tags") or []],
            posted_at=parse_dt(item.get("date") or item.get("epoch")),
            description_html=item.get("description"),
            salary_min=sal_min,
            salary_max=sal_max,
            salary_currency="USD" if (sal_min or sal_max) else None,
            salary_period="year" if (sal_min or sal_max) else None,
        )
