"""Interactive CLI for hand-labelling the skill gold set.

You read each posting and type the skills it asks for. The tool never pre-fills or
suggests skills from the extractors, so the labels stay independent of the methods they
are used to evaluate. Aliases are normalised to canonical names; anything not in the
taxonomy is kept as an out-of-taxonomy label (it still counts against recall, honestly).
"""

from __future__ import annotations

import json
import random
from collections import defaultdict
from datetime import UTC, datetime

from rich.console import Console
from rich.panel import Panel
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.config import get_settings
from core.models import Job
from ml.labels import append_gold, read_gold
from pipelines.skills.taxonomy import get_taxonomy

console = Console()


def sample_jobs(session: Session, n: int = 300, seed: int = 13) -> list[int]:
    """Stratified random sample by source, saved so the gold set is reproducible."""
    path = get_settings().gold_dir / "sample.json"
    if path.exists():
        return json.loads(path.read_text())["job_ids"]
    jobs = session.execute(
        select(Job.id, Job.source_id).where(
            Job.duplicate_of_id.is_(None), Job.cleaned_text.is_not(None), Job.role_family != "other"
        )
    ).all()
    by_src: dict[int, list[int]] = defaultdict(list)
    for jid, sid in jobs:
        by_src[sid].append(jid)
    rng = random.Random(seed)
    total = sum(len(v) for v in by_src.values())
    picked: list[int] = []
    for ids in by_src.values():
        k = max(1, round(n * len(ids) / total)) if total else 0
        picked += rng.sample(ids, min(k, len(ids)))
    rng.shuffle(picked)
    picked = picked[:n]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "seed": seed,
                "n": len(picked),
                "job_ids": picked,
                "created_at": datetime.now(UTC).isoformat(),
            }
        )
    )
    return picked


def run_labeler(session: Session, labeler: str, n: int = 300) -> None:
    tax = get_taxonomy()
    ids = sample_jobs(session, n)
    done = {r["job_id"] for r in read_gold()}
    todo = [i for i in ids if i not in done]
    console.print(
        f"[bold]{len(done)}[/] labelled, [bold]{len(todo)}[/] to go. "
        "Type skills separated by commas. Commands: [cyan]s[/] skip, [cyan]q[/] quit, "
        "[cyan]?[/] show taxonomy names, [cyan]-[/] none."
    )
    for jid in todo:
        job = session.get(Job, jid)
        if job is None:
            continue
        console.print(
            Panel(
                (job.cleaned_text or "")[:3500],
                title=f"#{jid}  {job.title}  @ {job.company or '?'}",
                subtitle=job.url,
            )
        )
        while True:
            ans = console.input("[bold green]skills>[/] ").strip()
            if ans == "?":
                console.print(", ".join(sorted(tax.names)))
                continue
            break
        if ans.lower() == "q":
            break
        if ans.lower() == "s":
            continue
        entered = [] if ans == "-" else [a.strip() for a in ans.split(",") if a.strip()]
        known: list[str] = []
        unknown: list[str] = []
        for e in entered:
            c = tax.canonical(e)
            (known if c else unknown).append(c or e)
        if unknown:
            console.print(f"[yellow]Not in taxonomy (kept as-is):[/] {', '.join(unknown)}")
        append_gold(
            {
                "job_id": jid,
                "skills": sorted(set(known)),
                "unknown": unknown,
                "labeler": labeler,
                "labeled_at": datetime.now(UTC).isoformat(),
            }
        )
        console.print(f"[dim]saved: {', '.join(sorted(set(known))) or '(none)'}[/]\n")
