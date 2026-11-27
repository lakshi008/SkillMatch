"""Adzuna Jobs API (https://developer.adzuna.com). Requires a free app_id/app_key.

Terms: personal/academic research use is permitted; every displayed advert must carry the
label "Jobs by Adzuna" linking to Adzuna. Adzuna *predicted* salaries are dropped (showing
them would need separate "Adzuna Jobsworth" labelling). Descriptions from the API are
truncated snippets, which limits skill recall for this source; this is documented.
This collector queries a few search terms, so absence from a run is NOT treated as removal.
"""

from __future__ import annotations

from typing import Any

from core.config import get_settings
from pipelines.collectors.base import Collector, ParsedJob, SourceInfo
from pipelines.collectors.http import PoliteClient
from pipelines.collectors.util import parse_dt, positive_or_none

API_URL = "https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"


class AdzunaCollector(Collector):
    info = SourceInfo(
        key="adzuna",
        name="Adzuna",
        homepage="https://www.adzuna.com",
        terms_url="https://developer.adzuna.com/docs/terms_of_service",
        attribution="Jobs by Adzuna",
    )
    supports_removal_tracking = False

    def is_configured(self) -> tuple[bool, str]:
        s = get_settings()
        if not (s.adzuna_app_id and s.adzuna_app_key):
            return (
                False,
                "ADZUNA_APP_ID / ADZUNA_APP_KEY not set (free key at developer.adzuna.com)",
            )
        return True, ""

    def fetch_raw(self, client: PoliteClient) -> list[dict[str, Any]]:
        s = get_settings()
        items: list[dict[str, Any]] = []
        for query in [q.strip() for q in s.adzuna_queries.split(",") if q.strip()]:
            for page in range(1, s.adzuna_max_pages + 1):
                data = client.get_json(
                    API_URL.format(country=s.adzuna_country, page=page),
                    params={
                        "app_id": s.adzuna_app_id,
                        "app_key": s.adzuna_app_key,
                        "what": query,
                        "results_per_page": 50,
                        "content-type": "application/json",
                    },
                )
                results = data.get("results", [])
                for r in results:
                    r["_query"] = query
                    r["_country"] = s.adzuna_country
                items.extend(results)
                if len(results) < 50:
                    break
        return items

    def parse(self, item: dict[str, Any]) -> ParsedJob | None:
        if not item.get("id"):
            return None
        predicted = str(item.get("salary_is_predicted", "0")) == "1"
        sal_min = None if predicted else positive_or_none(item.get("salary_min"))
        sal_max = None if predicted else positive_or_none(item.get("salary_max"))
        currency = {
            "gb": "GBP",
            "us": "USD",
            "in": "INR",
            "de": "EUR",
            "ca": "CAD",
            "au": "AUD",
            "fr": "EUR",
            "nl": "EUR",
            "sg": "SGD",
        }.get(str(item.get("_country", "")).lower())
        return ParsedJob(
            source_job_id=str(item["id"]),
            url=item.get("redirect_url") or "https://www.adzuna.com",
            title=(item.get("title") or "").strip(),
            company=((item.get("company") or {}).get("display_name") or "").strip() or None,
            location=((item.get("location") or {}).get("display_name") or "").strip() or None,
            tags=[
                t
                for t in [(item.get("category") or {}).get("label"), item.get("contract_time")]
                if t
            ],
            posted_at=parse_dt(item.get("created")),
            description_html=item.get("description"),
            salary_min=sal_min,
            salary_max=sal_max,
            salary_currency=currency if (sal_min or sal_max) else None,
            salary_period="year" if (sal_min or sal_max) else None,
        )
