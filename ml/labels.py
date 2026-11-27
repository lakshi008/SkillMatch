"""Read/write helpers for human-made labels. All files live under data/ (gitignored)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from core.config import get_settings


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def _append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def gold_path() -> Path:
    return get_settings().gold_dir / "gold_skills.jsonl"


def read_gold() -> list[dict[str, Any]]:
    # Latest label per job wins (lets you correct mistakes by relabelling).
    rows = {r["job_id"]: r for r in _read_jsonl(gold_path())}
    return list(rows.values())


def append_gold(row: dict[str, Any]) -> None:
    _append_jsonl(gold_path(), row)


def profiles_path() -> Path:
    return get_settings().ratings_dir / "profiles.jsonl"


def ratings_path() -> Path:
    return get_settings().ratings_dir / "ratings.jsonl"


def read_profiles() -> dict[str, dict[str, Any]]:
    return {p["profile_id"]: p for p in _read_jsonl(profiles_path())}


def append_profile(row: dict[str, Any]) -> None:
    _append_jsonl(profiles_path(), row)


def read_ratings() -> list[dict[str, Any]]:
    # Latest rating per (profile, job, rater) wins.
    rows = {(r["profile_id"], r["job_id"], r["rater"]): r for r in _read_jsonl(ratings_path())}
    return list(rows.values())


def append_rating(row: dict[str, Any]) -> None:
    _append_jsonl(ratings_path(), row)
