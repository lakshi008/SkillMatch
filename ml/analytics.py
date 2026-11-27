"""Market analytics, all computed from collected data at build time.

- trends: share of jobs mentioning each skill per snapshot day (from `snapshot_jobs`, so a
  day only counts what was actually observed that day). DuckDB runs the aggregation.
- cooccurrence: skill pairs appearing together, with count and lift.
- clusters: KMeans over IDF-weighted skill vectors, k chosen by silhouette, labelled by the
  skills most over-represented in each cluster (class-based TF-IDF).
- salary: yearly salary midpoints per currency and role family, only where postings stated
  a salary (Adzuna predicted salaries are excluded at collection).
- breakdowns: companies, locations, remote share, sources, seniority.
"""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from itertools import combinations
from typing import Any

import duckdb
import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.models import Job, JobSkill, Skill, Snapshot, SnapshotJob, Source
from ml.corpus import SKILL_METHOD, Corpus
from pipelines.text import ROLE_FAMILY_LABELS


def compute_all_analytics(session: Session, corpus: Corpus) -> dict[str, Any]:
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "overview": overview(corpus),
        "trends": skill_trends(session),
        "cooccurrence": cooccurrence(corpus),
        "clusters": clusters(corpus),
        "salary": salary_stats(corpus),
        "breakdowns": breakdowns(corpus),
        "role_family_labels": ROLE_FAMILY_LABELS,
    }


def overview(corpus: Corpus) -> dict[str, Any]:
    n = corpus.n_jobs
    df = np.asarray((corpus.weights > 0).sum(axis=0)).ravel()
    order = np.argsort(-df)[:30]
    return {
        "jobs_indexed": n,
        "top_skills": [
            {
                "skill": corpus.skill_names[i],
                "jobs": int(df[i]),
                "share": round(float(df[i]) / n, 4) if n else 0,
            }
            for i in order
            if df[i] > 0
        ],
        "role_families": dict(Counter(j["role_family"] for j in corpus.jobs).most_common()),
        "seniority": dict(Counter(j["seniority"] for j in corpus.jobs).most_common()),
        "sources": dict(Counter(j["source_name"] for j in corpus.jobs).most_common()),
        "jobs_with_salary": sum(1 for j in corpus.jobs if j["salary_min"] or j["salary_max"]),
    }


def skill_trends(session: Session, top_n: int = 15) -> dict[str, Any]:
    snap = pd.DataFrame(
        session.execute(
            select(SnapshotJob.job_id, Snapshot.snapshot_date).join(
                Snapshot, Snapshot.id == SnapshotJob.snapshot_id
            )
        ).all(),
        columns=["job_id", "day"],
    )
    jobs = pd.DataFrame(
        session.execute(select(Job.id, Job.duplicate_of_id, Job.role_family)).all(),
        columns=["job_id", "dup_of", "role_family"],
    )
    js = pd.DataFrame(
        session.execute(
            select(JobSkill.job_id, Skill.name)
            .join(Skill, Skill.id == JobSkill.skill_id)
            .where(JobSkill.method == SKILL_METHOD)
        ).all(),
        columns=["job_id", "skill"],
    )
    if snap.empty:
        return {"days": [], "series": [], "n_days": 0}
    # Explicit nullable integer / date types so NULL handling never depends on the
    # pandas-to-DuckDB conversion of NaN.
    jobs["dup_of"] = jobs["dup_of"].astype("Int64")
    jobs["job_id"] = jobs["job_id"].astype("Int64")
    snap["job_id"] = snap["job_id"].astype("Int64")
    snap["day"] = pd.to_datetime(snap["day"]).dt.date
    js["job_id"] = js["job_id"].astype("Int64")
    con = duckdb.connect()
    con.register("snap", snap)
    con.register("jobs", jobs)
    con.register("js", js)
    # Map duplicates to their canonical id so a job seen on two sources counts once per day.
    base = """
        WITH seen AS (
          SELECT DISTINCT s.day, COALESCE(j.dup_of, j.job_id) AS cid
          FROM snap s JOIN jobs j ON j.job_id = s.job_id
          WHERE j.role_family IS NOT NULL AND j.role_family <> 'other'
        )
    """
    totals = con.execute(
        base + "SELECT day, COUNT(*) AS n FROM seen GROUP BY day ORDER BY day"
    ).df()
    counts = con.execute(
        base
        + """
        SELECT seen.day, js.skill, COUNT(DISTINCT seen.cid) AS c
        FROM seen JOIN js ON js.job_id = seen.cid
        GROUP BY seen.day, js.skill
    """
    ).df()
    con.close()
    if totals.empty:
        return {"days": [], "series": [], "n_days": 0}
    days = [str(d)[:10] for d in totals["day"]]
    tot = dict(zip(days, totals["n"], strict=True))
    counts["day"] = counts["day"].astype(str).str[:10]
    top = counts.groupby("skill")["c"].sum().sort_values(ascending=False).head(top_n).index
    series = []
    for skill in top:
        sub = counts[counts.skill == skill].set_index("day")["c"]
        series.append(
            {
                "skill": skill,
                "points": [
                    {
                        "day": d,
                        "share": round(float(sub.get(d, 0)) / tot[d], 4),
                        "jobs": int(sub.get(d, 0)),
                    }
                    for d in days
                ],
            }
        )
    return {
        "days": days,
        "jobs_per_day": [int(tot[d]) for d in days],
        "series": series,
        "n_days": len(days),
    }


def cooccurrence(corpus: Corpus, max_edges: int = 120) -> dict[str, Any]:
    n = corpus.n_jobs
    if n == 0:
        return {"nodes": [], "edges": []}
    sets = [[s["name"] for s in j["skills"]] for j in corpus.jobs]
    df = Counter(s for ss in sets for s in set(ss))
    pairs: Counter = Counter()
    for ss in sets:
        for a, b in combinations(sorted(set(ss)), 2):
            pairs[(a, b)] += 1
    min_support = max(3, int(0.005 * n))
    edges = []
    for (a, b), c in pairs.items():
        if c < min_support:
            continue
        lift = (c / n) / ((df[a] / n) * (df[b] / n))
        edges.append({"source": a, "target": b, "count": c, "lift": round(lift, 3)})
    edges.sort(key=lambda e: (-e["count"], -e["lift"]))
    edges = edges[:max_edges]
    used = {e["source"] for e in edges} | {e["target"] for e in edges}
    from pipelines.skills.taxonomy import get_taxonomy

    tax = get_taxonomy()
    nodes = [{"id": s, "jobs": df[s], "category": tax.category(s)} for s in used]
    return {"nodes": nodes, "edges": edges, "min_support": min_support}


def clusters(corpus: Corpus, k_range: range = range(5, 13)) -> dict[str, Any]:
    from sklearn.cluster import KMeans
    from sklearn.decomposition import TruncatedSVD
    from sklearn.metrics import silhouette_score
    from sklearn.preprocessing import normalize

    X = corpus.weights
    has = np.asarray((X > 0).sum(axis=1)).ravel() >= 2
    if has.sum() < 60:
        return {
            "status": "insufficient_data",
            "min_jobs_needed": 60,
            "jobs_with_2plus_skills": int(has.sum()),
            "clusters": [],
            "points": [],
        }
    rows = np.where(has)[0]
    Xn = normalize(X[rows])
    svd = TruncatedSVD(n_components=min(30, Xn.shape[1] - 1), random_state=42)
    Z = normalize(svd.fit_transform(Xn))
    sample = np.random.default_rng(42).choice(len(rows), size=min(2000, len(rows)), replace=False)
    best = (None, -1.0, 0)
    for k in k_range:
        if k >= len(rows):
            break
        km = KMeans(n_clusters=k, n_init=10, random_state=42).fit(Z)
        sil = silhouette_score(Z[sample], km.labels_[sample])
        if sil > best[1]:
            best = (km, float(sil), k)
    km, sil, k = best
    assert km is not None
    labels = km.labels_
    binary = (X[rows] > 0).toarray()
    overall = binary.mean(axis=0) + 1e-9
    out_clusters = []
    for c in range(k):
        members = labels == c
        freq = binary[members].mean(axis=0)
        ctfidf = freq * np.log1p(freq / overall)
        top = np.argsort(-ctfidf)[:6]
        fam = Counter(corpus.jobs[rows[i]]["role_family"] for i in np.where(members)[0])
        dom = fam.most_common(1)[0][0]
        top_skills = [corpus.skill_names[i] for i in top if freq[i] > 0]
        out_clusters.append(
            {
                "id": c,
                "size": int(members.sum()),
                "label": f"{ROLE_FAMILY_LABELS.get(dom, dom)}: {', '.join(top_skills[:3])}",
                "top_skills": [
                    {"skill": corpus.skill_names[i], "share": round(float(freq[i]), 3)}
                    for i in top
                    if freq[i] > 0
                ],
                "role_families": dict(fam.most_common(4)),
            }
        )
    coords = TruncatedSVD(n_components=2, random_state=0).fit_transform(Xn)
    pts_idx = np.random.default_rng(0).choice(len(rows), size=min(1200, len(rows)), replace=False)
    points = [
        {
            "x": round(float(coords[i, 0]), 4),
            "y": round(float(coords[i, 1]), 4),
            "cluster": int(labels[i]),
            "title": corpus.jobs[rows[i]]["title"][:80],
        }
        for i in pts_idx
    ]
    return {
        "status": "ok",
        "k": k,
        "silhouette": round(sil, 4),
        "n_jobs": len(rows),
        "clusters": sorted(out_clusters, key=lambda c: -c["size"]),
        "points": points,
    }


def salary_stats(corpus: Corpus) -> dict[str, Any]:
    rows = []
    factor = {"year": 1, "month": 12, "week": 52, "day": 260, "hour": 2080}
    for j in corpus.jobs:
        lo, hi = j["salary_min"], j["salary_max"]
        if not (lo or hi) or not j["salary_currency"]:
            continue
        mid = ((lo or hi) + (hi or lo)) / 2 * factor.get(j["salary_period"] or "year", 1)
        rows.append(
            {
                "currency": j["salary_currency"],
                "role_family": j["role_family"],
                "yearly_mid": mid,
                "seniority": j["seniority"],
            }
        )
    if not rows:
        return {"n": 0, "by_currency": []}
    df = pd.DataFrame(rows)
    out = []
    for cur, g in df.groupby("currency"):
        fams = []
        for fam, gg in g.groupby("role_family"):
            v = gg["yearly_mid"]
            fams.append(
                {
                    "role_family": fam,
                    "n": len(v),
                    "p25": float(v.quantile(0.25)),
                    "median": float(v.median()),
                    "p75": float(v.quantile(0.75)),
                }
            )
        hist, edges = np.histogram(g["yearly_mid"], bins=min(20, max(5, len(g) // 5)))
        out.append(
            {
                "currency": cur,
                "n": len(g),
                "median": float(g["yearly_mid"].median()),
                "by_role_family": sorted(fams, key=lambda f: -f["n"]),
                "histogram": [
                    {"from": float(edges[i]), "to": float(edges[i + 1]), "count": int(hist[i])}
                    for i in range(len(hist))
                ],
            }
        )
    return {
        "n": len(rows),
        "by_currency": sorted(out, key=lambda c: -c["n"]),
        "note": "Only postings that stated a salary. Not converted between currencies.",
    }


def breakdowns(corpus: Corpus) -> dict[str, Any]:
    n = corpus.n_jobs
    companies = Counter(j["company"] for j in corpus.jobs if j["company"])
    locations = Counter(j["location"] for j in corpus.jobs if j["location"])
    remote = sum(1 for j in corpus.jobs if j["is_remote"])
    return {
        "top_companies": [{"name": c, "jobs": k} for c, k in companies.most_common(20)],
        "top_locations": [{"name": c, "jobs": k} for c, k in locations.most_common(20)],
        "remote_share": round(remote / n, 4) if n else None,
    }


def source_freshness(session: Session) -> list[dict[str, Any]]:
    from core.models import Run

    out = []
    for s in session.scalars(select(Source).order_by(Source.name)):
        last_ok = session.scalar(
            select(Run)
            .where(Run.source_id == s.id, Run.status == "ok")
            .order_by(Run.finished_at.desc())
            .limit(1)
        )
        last_any = session.scalar(
            select(Run).where(Run.source_id == s.id).order_by(Run.started_at.desc()).limit(1)
        )
        active = session.scalar(
            select(Job.id).where(Job.source_id == s.id, Job.removed.is_(False)).limit(1)
        )
        from sqlalchemy import func

        count = (
            session.scalar(
                select(func.count(Job.id)).where(
                    Job.source_id == s.id, Job.removed.is_(False), Job.duplicate_of_id.is_(None)
                )
            )
            or 0
        )
        out.append(
            {
                "key": s.key,
                "name": s.name,
                "homepage": s.homepage,
                "terms_url": s.terms_url,
                "attribution": s.attribution,
                "enabled": s.enabled,
                "active_jobs": int(count) if active else 0,
                "last_success": last_ok.finished_at.isoformat()
                if last_ok and last_ok.finished_at
                else None,
                "last_status": last_any.status if last_any else None,
                "last_message": last_any.message if last_any else None,
                "last_zero_flag": bool(last_any.zero_result_flag) if last_any else None,
            }
        )
    return out
