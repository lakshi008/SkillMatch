"""Loads the hand-curated taxonomy and keeps the `skills` table in sync with it."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.models import Skill

TAXONOMY_PATH = Path(__file__).with_name("taxonomy.yaml")


@dataclass
class SkillDef:
    name: str
    category: str
    aliases: list[str] = field(default_factory=list)
    exact: list[str] = field(default_factory=list)

    @property
    def surface_forms(self) -> list[str]:
        forms = list(self.aliases) + list(self.exact)
        if not self.exact:
            forms.append(self.name)
        return list(dict.fromkeys(forms))


@dataclass
class Taxonomy:
    skills: list[SkillDef]

    def __post_init__(self) -> None:
        self.by_name = {s.name: s for s in self.skills}
        self._lookup: dict[str, str] = {}
        for s in self.skills:
            self._lookup[s.name.lower()] = s.name
            for a in s.aliases:
                self._lookup[a.lower()] = s.name
            for e in s.exact:
                self._lookup.setdefault(e.lower(), s.name)

    def canonical(self, text: str) -> str | None:
        """Map any alias / name (case-insensitive) to the canonical skill name."""
        return self._lookup.get(text.strip().lower())

    def category(self, name: str) -> str:
        s = self.by_name.get(name)
        return s.category if s else "unknown"

    @property
    def names(self) -> list[str]:
        return [s.name for s in self.skills]


def load_taxonomy(path: Path = TAXONOMY_PATH) -> Taxonomy:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return Taxonomy(
        [
            SkillDef(
                name=str(s["name"]),
                category=str(s["category"]),
                aliases=[str(a) for a in s.get("aliases", [])],
                exact=[str(e) for e in s.get("exact", [])],
            )
            for s in data["skills"]
        ]
    )


@lru_cache
def get_taxonomy() -> Taxonomy:
    return load_taxonomy()


def sync_skills_table(session: Session, taxonomy: Taxonomy | None = None) -> dict[str, int]:
    """Upsert taxonomy skills; returns name -> id."""
    tax = taxonomy or get_taxonomy()
    existing = {s.name: s for s in session.scalars(select(Skill))}
    for sd in tax.skills:
        row = existing.get(sd.name)
        if row is None:
            row = Skill(name=sd.name, category=sd.category, aliases=sd.aliases + sd.exact)
            session.add(row)
            existing[sd.name] = row
        else:
            row.category, row.aliases = sd.category, sd.aliases + sd.exact
    session.flush()
    return {name: row.id for name, row in existing.items()}
