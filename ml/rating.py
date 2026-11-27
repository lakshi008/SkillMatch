"""Human relevance rating tool (CLI).

1. `skillmatch rate add-profile` creates a rater profile. Only a skill list is stored, and
   only after the person confirms consent. A resume can be used to *suggest* skills; the
   file is read in memory and never stored.
2. `skillmatch rate session` shows jobs for a profile and asks for a 0/1/2 rating:
     0 = not relevant, 1 = somewhat relevant, 2 = highly relevant (would apply).
   Candidates are pooled from the top results of every method and shuffled, and the
   method is hidden, so ratings are not biased towards any one method (TREC-style pooling).
"""

from __future__ import annotations

import random
import uuid
from datetime import UTC, datetime
from pathlib import Path

from rich.console import Console
from rich.panel import Panel

from ml.labels import append_profile, append_rating, read_profiles, read_ratings
from ml.matching import MatchEngine, Profile
from pipelines.skills.taxonomy import get_taxonomy

console = Console()
POOL_DEPTH = 10


def add_profile(label: str, resume: Path | None = None) -> str:
    tax = get_taxonomy()
    suggested: list[str] = []
    if resume:
        from ml.resume import extract_resume_text
        from pipelines.skills.extract import DictionaryExtractor

        text = extract_resume_text(resume.read_bytes(), resume.name)
        suggested = sorted({e.skill for e in DictionaryExtractor().extract(text)})
        del text
        console.print(f"Skills found in the resume: {', '.join(suggested) or '(none)'}")
    raw = console.input("Enter/confirm skills (comma separated, empty = keep suggested): ").strip()
    entered = [s.strip() for s in raw.split(",") if s.strip()] if raw else suggested
    skills = sorted({tax.canonical(s) or s for s in entered})
    consent = (
        console.input(
            "Does this person consent to storing this skill list (no name, no resume) locally "
            "for evaluation? [y/N] "
        )
        .strip()
        .lower()
        == "y"
    )
    if not consent:
        console.print("[red]No consent; nothing saved.[/]")
        return ""
    pid = uuid.uuid4().hex[:8]
    append_profile(
        {
            "profile_id": pid,
            "label": label,
            "skills": skills,
            "consent": True,
            "created_at": datetime.now(UTC).isoformat(),
        }
    )
    console.print(f"Saved profile [bold]{pid}[/] with {len(skills)} skills.")
    return pid


def pooled_candidates(engine: MatchEngine, profile: Profile, seed: int = 0) -> list[int]:
    ids: list[int] = []
    for m in engine.available_methods():
        for r in engine.match(profile, method=m, top_k=POOL_DEPTH):
            ids.append(r["job"]["id"])
    ids = list(dict.fromkeys(ids))
    random.Random(seed).shuffle(ids)
    return ids


def run_session(profile_id: str, rater: str) -> None:
    profiles = read_profiles()
    if profile_id not in profiles:
        console.print(
            f"[red]Unknown profile {profile_id}. Known: {', '.join(profiles) or 'none'}[/]"
        )
        return
    engine = MatchEngine()
    if not engine.ready:
        console.print("[red]No index yet. Run `skillmatch build` first.[/]")
        return
    p = profiles[profile_id]
    profile = Profile(skills=p["skills"])
    done = {
        r["job_id"] for r in read_ratings() if r["profile_id"] == profile_id and r["rater"] == rater
    }
    cands = [
        c for c in pooled_candidates(engine, profile, seed=hash(profile_id) % 1000) if c not in done
    ]
    assert engine.corpus is not None
    by_id = {j["id"]: j for j in engine.corpus.jobs}
    console.print(f"Profile skills: [cyan]{', '.join(p['skills'])}[/]")
    console.print(
        f"{len(cands)} jobs to rate. 0 = not relevant, 1 = somewhat, 2 = highly "
        "relevant. s = skip, q = quit."
    )
    for jid in cands:
        j = by_id[jid]
        skills = ", ".join(s["name"] + ("" if s["required"] else " (pref)") for s in j["skills"])
        console.print(
            Panel(
                f"{j['snippet']}\n\n[b]Skills:[/] {skills or '(none extracted)'}\n"
                f"[dim]{j['url']}[/]",
                title=f"{j['title']} @ {j['company'] or '?'} ({j['source_name']})",
            )
        )
        ans = ""
        while ans not in {"0", "1", "2", "s", "q"}:
            ans = console.input("rating> ").strip().lower()
        if ans == "q":
            break
        if ans == "s":
            continue
        append_rating(
            {
                "profile_id": profile_id,
                "job_id": jid,
                "rating": int(ans),
                "rater": rater,
                "rated_at": datetime.now(UTC).isoformat(),
            }
        )
