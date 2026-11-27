from __future__ import annotations

from pipelines.collectors.adzuna import AdzunaCollector
from pipelines.collectors.arbeitnow import ArbeitnowCollector
from pipelines.collectors.base import Collector
from pipelines.collectors.hn_whoishiring import HNWhoIsHiringCollector
from pipelines.collectors.jobicy import JobicyCollector
from pipelines.collectors.remoteok import RemoteOKCollector

ALL_COLLECTORS: dict[str, type[Collector]] = {
    c.info.key: c
    for c in (
        RemoteOKCollector,
        JobicyCollector,
        HNWhoIsHiringCollector,
        AdzunaCollector,
        ArbeitnowCollector,
    )
}


def get_collector(key: str) -> Collector:
    if key not in ALL_COLLECTORS:
        raise KeyError(f"Unknown source '{key}'. Known: {', '.join(ALL_COLLECTORS)}")
    return ALL_COLLECTORS[key]()
