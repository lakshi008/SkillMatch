"""`skillmatch` command-line interface.

Typical daily flow:  skillmatch pipeline   (= collect -> process -> build)
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table
from sqlalchemy import func, select

from core.config import REPO_ROOT, get_settings
from core.db import get_sessionmaker
from core.logging import setup_logging

app = typer.Typer(help="SkillMatch data + ML pipeline", no_args_is_help=True)
rate_app = typer.Typer(help="Collect human relevance ratings (evaluation labels)")
app.add_typer(rate_app, name="rate")
console = Console()


@app.callback()
def _main() -> None:
    setup_logging()


@app.command("init-db")
def init_db() -> None:
    """Create/upgrade the database schema (Alembic migrations)."""
    from alembic.config import Config

    from alembic import command

    cfg = Config(str(REPO_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(REPO_ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", get_settings().database_url)
    command.upgrade(cfg, "head")
    console.print("[green]Database schema is up to date.[/]")


@app.command()
def collect(
    source: Annotated[list[str] | None, typer.Option("--source", "-s")] = None,
    force: Annotated[bool, typer.Option(help="Refetch even if today's snapshot exists")] = False,
) -> None:
    """Collect jobs from every enabled source (one idempotent snapshot per source per day)."""
    from pipelines.collect import collect_all

    results = collect_all(get_sessionmaker(), sources=source or None, force=force)
    t = Table(title="Collection results")
    for col in ("source", "status", "parsed", "new", "updated", "dropped from feed", "note"):
        t.add_column(col)
    for r in results:
        colour = {"ok": "green", "failed": "red", "skipped": "yellow"}.get(r.status, "white")
        t.add_row(
            r.source,
            f"[{colour}]{r.status}[/]",
            str(r.fetched),
            str(r.new),
            str(r.updated),
            str(r.removed),
            r.message[:70],
        )
    console.print(t)


@app.command()
def status() -> None:
    """Show per-source health: last run, job counts, zero-result flags, snapshot days."""
    from core.models import Job, Run, Snapshot, Source

    with get_sessionmaker()() as s:
        t = Table(title="Source status")
        for col in (
            "source",
            "enabled",
            "active jobs",
            "total",
            "days",
            "last run",
            "status",
            "last parsed",
            "zero?",
        ):
            t.add_column(col)
        for src in s.scalars(select(Source).order_by(Source.key)):
            active = (
                s.scalar(
                    select(func.count(Job.id)).where(
                        Job.source_id == src.id, Job.removed.is_(False)
                    )
                )
                or 0
            )
            total = s.scalar(select(func.count(Job.id)).where(Job.source_id == src.id)) or 0
            days = (
                s.scalar(select(func.count(Snapshot.id)).where(Snapshot.source_id == src.id)) or 0
            )
            run = s.scalar(
                select(Run).where(Run.source_id == src.id).order_by(Run.started_at.desc()).limit(1)
            )
            t.add_row(
                src.key,
                "yes" if src.enabled else "no",
                str(active),
                str(total),
                str(days),
                run.started_at.strftime("%Y-%m-%d %H:%M") if run else "-",
                run.status if run else "-",
                str(run.jobs_fetched) if run else "-",
                "[red]YES[/]" if run and run.zero_result_flag else "no",
            )
        console.print(t)
        processed = s.scalar(select(func.count(Job.id)).where(Job.processed_at.is_not(None))) or 0
        dups = s.scalar(select(func.count(Job.id)).where(Job.duplicate_of_id.is_not(None))) or 0
        console.print(f"Processed jobs: {processed}   Duplicates marked: {dups}")
    manifest = get_settings().artifacts_dir / "manifest.json"
    if manifest.exists():
        console.print(f"Index: {json.loads(manifest.read_text())}")
    else:
        console.print("Index: not built yet (run `skillmatch build`)")


@app.command()
def process(
    all_jobs: Annotated[bool, typer.Option("--all", help="Reprocess every job")] = False,
) -> None:
    """Clean text, normalise fields, extract skills, deduplicate, write a quality report."""
    from pipelines.process import process as run

    with get_sessionmaker()() as s:
        report = run(s, reprocess_all=all_jobs)
        s.commit()
    console.print_json(
        data={
            "rows": report["rows"],
            "duplicates": report["duplicates"],
            "this_run": report["this_run"],
        }
    )
    console.print(f"Full report: {get_settings().reports_dir}")


@app.command()
def build() -> None:
    """Build search indexes, embeddings and market analytics from processed jobs."""
    from ml.corpus import build_artifacts

    with get_sessionmaker()() as s:
        manifest = build_artifacts(s)
    console.print_json(data=manifest)


@app.command()
def pipeline(
    force: bool = False,
    publish: Annotated[bool, typer.Option(help="Also store the built indexes in Postgres")] = False,
) -> None:
    """collect -> process -> build (what the daily cron runs)."""
    collect(source=None, force=force)
    process(all_jobs=False)
    build()
    if publish:
        publish_artifacts()


@app.command("publish-artifacts")
def publish_artifacts() -> None:
    """Store the built indexes in Postgres so a host with an ephemeral disk can pull them."""
    from ml.bundle import publish as do_publish

    with get_sessionmaker()() as s:
        info = do_publish(s)
        s.commit()
    console.print(
        f"[green]Published[/] {info['n_jobs_indexed']} jobs, {info['size_bytes'] / 1e6:.1f} MB"
    )


@app.command("pull-artifacts")
def pull_artifacts() -> None:
    """Download the newest published indexes from Postgres into DATA_DIR/artifacts."""
    from ml.bundle import pull as do_pull

    with get_sessionmaker()() as s:
        manifest = do_pull(s)
    if manifest is None:
        console.print("[yellow]No published artifacts yet.[/] Run the pipeline with --publish.")
    else:
        console.print(f"[green]Pulled[/] artifacts built at {manifest.get('built_at')}")


@app.command("label-gold")
def label_gold(
    labeler: Annotated[str, typer.Option(help="Your name or initials")], n: int = 300
) -> None:
    """Hand-label skills for a stratified sample of postings (the gold set)."""
    from pipelines.label_gold import run_labeler

    with get_sessionmaker()() as s:
        run_labeler(s, labeler, n)


@app.command("eval-skills")
def eval_skills() -> None:
    """Precision/recall/F1 of each extractor against your gold labels."""
    from ml.evaluation import evaluate_skills, load_results, log_mlflow, save_results

    with get_sessionmaker()() as s:
        skills = evaluate_skills(s)
    matching = load_results()["matching"]
    save_results(skills, matching)
    log_mlflow(skills, {})
    console.print_json(data=skills)


@app.command("eval-match")
def eval_match(train: bool = True) -> None:
    """NDCG@10 / MRR / P@K per method on human ratings; trains the LightGBM ranker."""
    from ml.evaluation import evaluate_matching, load_results, log_mlflow, save_results
    from ml.matching import MatchEngine

    matching = evaluate_matching(MatchEngine(), train_ranker=train)
    skills = load_results()["skills"]
    save_results(skills, matching)
    log_mlflow({}, matching)
    console.print_json(data=matching)


@rate_app.command("add-profile")
def rate_add_profile(
    label: Annotated[str, typer.Option(help="Non-identifying label, e.g. 'peer-1'")],
    resume: Annotated[Path | None, typer.Option(exists=True)] = None,
) -> None:
    from ml.rating import add_profile

    add_profile(label, resume)


@rate_app.command("session")
def rate_session(
    profile: Annotated[str, typer.Option()], rater: Annotated[str, typer.Option()]
) -> None:
    from ml.rating import run_session

    run_session(profile, rater)


@app.command("suggest-skills")
def suggest_skills(top: int = 40) -> None:
    """List frequent terms from collected data that are NOT in the taxonomy (for review)."""
    from core.models import Job
    from pipelines.skills.extract import candidate_phrases
    from pipelines.skills.taxonomy import get_taxonomy

    tax = get_taxonomy()
    counts: Counter = Counter()
    with get_sessionmaker()() as s:
        for text, tags in s.execute(
            select(Job.cleaned_text, Job.tags).where(Job.cleaned_text.is_not(None))
        ):
            for p in candidate_phrases(text or "", tags or []):
                if not tax.canonical(p):
                    counts[p.lower()] += 1
    t = Table(title="Candidate skills not in taxonomy (review before adding)")
    t.add_column("term")
    t.add_column("postings")
    for term, c in counts.most_common(top):
        t.add_row(term, str(c))
    console.print(t)


@app.command("record-fixtures")
def record_fixtures(per_source: int = 2) -> None:
    """Copy a tiny REAL sample from today's snapshots into tests/fixtures (clearly labelled)."""
    from pipelines.collect import read_snapshot

    raw = get_settings().raw_dir
    out = REPO_ROOT / "tests" / "fixtures"
    out.mkdir(parents=True, exist_ok=True)
    for src_dir in sorted(p for p in raw.glob("*") if p.is_dir()):
        latest = sorted(src_dir.glob("*.json.gz"))
        if not latest:
            continue
        items, _ = read_snapshot(latest[-1])
        sample = [i for i in items if "legal" in i][:1] + [i for i in items if "legal" not in i][
            :per_source
        ]
        (out / f"{src_dir.name}.json").write_text(
            json.dumps(
                {
                    "_fixture_note": (
                        "Tiny real sample recorded from the live API for parser tests. "
                        "Not used as product data."
                    ),
                    "_recorded_from": latest[-1].name,
                    "_recorded_at": datetime.now(UTC).isoformat(),
                    "items": sample,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        console.print(f"wrote tests/fixtures/{src_dir.name}.json ({len(sample)} items)")


if __name__ == "__main__":
    app()
