"""Hacker News "Ask HN: Who is hiring?" monthly threads, via the Algolia HN Search API
(https://hn.algolia.com/api). Limit: 10,000 requests/hour/IP; a run makes ~2 requests.

Each top-level comment in the latest thread is one hiring post. We keep only the comment
id, text and timestamp; author usernames are dropped before the snapshot is written.
Every post links back to its comment on news.ycombinator.com.
"""

from __future__ import annotations

import re
from typing import Any

from bs4 import BeautifulSoup

from pipelines.collectors.base import Collector, ParsedJob, SourceInfo
from pipelines.collectors.http import PoliteClient
from pipelines.collectors.util import parse_dt

SEARCH_URL = "https://hn.algolia.com/api/v1/search_by_date"
ITEM_URL = "https://hn.algolia.com/api/v1/items/{id}"
THREAD_TITLE = re.compile(r"^Ask HN: Who is hiring\?", re.IGNORECASE)
ROLE_WORDS = re.compile(
    r"engineer|developer|scientist|analyst|architect|devops|sre|designer|manager|"
    r"lead|programmer|researcher|intern|admin|specialist|consultant|head of|cto|founding",
    re.IGNORECASE,
)


class HNWhoIsHiringCollector(Collector):
    info = SourceInfo(
        key="hn_whoishiring",
        name="Hacker News: Who is hiring?",
        homepage="https://news.ycombinator.com",
        terms_url="https://hn.algolia.com/api",
        attribution="Posts from the monthly Hacker News 'Who is hiring?' thread, "
        "retrieved via the Algolia HN Search API. Each post links to its HN comment.",
    )

    def fetch_raw(self, client: PoliteClient) -> list[dict[str, Any]]:
        res = client.get_json(
            SEARCH_URL, params={"tags": "story,author_whoishiring", "hitsPerPage": 20}
        )
        thread = next(
            (h for h in res.get("hits", []) if THREAD_TITLE.match(h.get("title") or "")), None
        )
        if not thread:
            return []
        item = client.get_json(ITEM_URL.format(id=thread["objectID"]))
        out: list[dict[str, Any]] = []
        for c in item.get("children", []) or []:
            if not c.get("text"):
                continue  # deleted / flagged
            out.append(
                {
                    "id": c.get("id"),
                    "created_at": c.get("created_at"),
                    "text": c.get("text"),
                    "thread_id": thread["objectID"],
                    "thread_title": thread.get("title"),
                }
            )
        return out

    def parse(self, item: dict[str, Any]) -> ParsedJob | None:
        html = item.get("text") or ""
        soup = BeautifulSoup(html, "html.parser")
        # HN separates paragraphs with <p>; the first line is usually the "header" line.
        text = soup.get_text("\n")
        first_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
        parts = [p.strip() for p in re.split(r"\s*\|\s*", first_line) if p.strip()]
        if len(parts) < 2:
            return None  # not in the conventional "Company | Role | Location" format
        company = parts[0][:200]
        role = next((p for p in parts[1:] if ROLE_WORDS.search(p)), parts[1])
        location = next(
            (
                p
                for p in parts[1:]
                if p is not role and re.search(r"remote|onsite|hybrid|,", p, re.I)
            ),
            None,
        )
        return ParsedJob(
            source_job_id=str(item["id"]),
            url=f"https://news.ycombinator.com/item?id={item['id']}",
            title=role[:300],
            company=company,
            location=location[:300] if location else None,
            tags=[],
            posted_at=parse_dt(item.get("created_at")),
            description_html=html,
            salary_raw=first_line[:250],
        )
