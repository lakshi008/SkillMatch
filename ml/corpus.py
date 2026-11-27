"""Builds the in-memory job corpus and all retrieval artifacts from the database.

Artifacts (data/artifacts/):
  corpus.joblib      job metadata, skill sets, skill IDF, skill-weight matrix
  tfidf.joblib       fitted TfidfVectorizer + document matrix
  bm25.joblib        BM25Okapi over tokenised job text
  embeddings.faiss   FAISS inner-product index over normalised job embeddings (optional)
  analytics.json     precomputed market analytics (see ml/analytics.py)
  manifest.json      build time, counts, which optional backends were available
Only canonical (non-duplicate), still-listed, tech-family jobs are indexed for matching.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from scipy import sparse
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.config import get_settings
from core.logging import get_logger
from core.models import Job, JobSkill, Skill, Source

log = get_logger(__name__)
TOKEN_RX = re.compile(r"[a-z0-9][a-z0-9+#.\-]*")
REQUIRED_WEIGHT, PREFERRED_WEIGHT = 1.0, 0.5
SKILL_METHOD = "linked"  # improved extractor output is used for matching


def tokenize(text: str) -> list[str]:
    return [t.strip(".-") for t in TOKEN_RX.findall((text or "").lower()) if len(t) > 1]


@dataclass
class Corpus:
    jobs: list[dict[str, Any]]
    skill_names: list[str]
    skill_index: dict[str, int]
    idf: np.ndarray
    weights: sparse.csr_matrix  # jobs x skills, idf * (required 1.0 / preferred 0.5)
    required: sparse.csr_matrix  # jobs x skills, 1 if required
    texts: list[str] = field(default_factory=list)

    @property
    def n_jobs(self) -> int:
        return len(self.jobs)


def load_corpus_from_db(session: Session) -> Corpus:
    sources = {s.id: s for s in session.scalars(select(Source))}
    skills = {s.id: s.name for s in session.scalars(select(Skill))}
    jobs = list(
        session.scalars(
            select(Job)
            .where(
                Job.duplicate_of_id.is_(None),
                Job.removed.is_(False),
                Job.role_family.is_not(None),
                Job.role_family != "other",
            )
            .order_by(Job.id)
        )
    )
    job_pos = {j.id: i for i, j in enumerate(jobs)}
    rows = session.execute(
        select(JobSkill.job_id, JobSkill.skill_id, JobSkill.required).where(
            JobSkill.method == SKILL_METHOD
        )
    ).all()
    skill_names = sorted(set(skills.values()))
    sidx = {n: i for i, n in enumerate(skill_names)}
    req_entries: dict[tuple[int, int], bool] = {}
    for job_id, skill_id, required in rows:
        if job_id in job_pos and skill_id in skills:
            key = (job_pos[job_id], sidx[skills[skill_id]])
            req_entries[key] = req_entries.get(key, False) or bool(required)

    n, m = len(jobs), len(skill_names)
    df = np.zeros(m)
    for _, s in req_entries:
        df[s] += 1
    idf = np.log((1 + n) / (1 + df)) + 1.0  # smoothed IDF: rare skills weigh more
    r_idx = [k[0] for k in req_entries]
    c_idx = [k[1] for k in req_entries]
    w_vals = [
        idf[c] * (REQUIRED_WEIGHT if req_entries[(r, c)] else PREFERRED_WEIGHT)
        for r, c in zip(r_idx, c_idx, strict=True)
    ]
    weights = sparse.csr_matrix((w_vals, (r_idx, c_idx)), shape=(n, m))
    required = sparse.csr_matrix(
        (
            [1.0 if req_entries[(r, c)] else 0.0 for r, c in zip(r_idx, c_idx, strict=True)],
            (r_idx, c_idx),
        ),
        shape=(n, m),
    )
    required.eliminate_zeros()

    job_dicts, texts = [], []
    for i, j in enumerate(jobs):
        row = weights.getrow(i)
        skills_for_job = [
            {"name": skill_names[c], "required": bool(required[i, c])} for c in row.indices
        ]
        src = sources[j.source_id]
        job_dicts.append(
            {
                "id": j.id,
                "title": j.title,
                "company": j.company,
                "url": j.url,
                "source_key": src.key,
                "source_name": src.name,
                "location": j.location_normalized,
                "is_remote": j.is_remote,
                "posted_at": j.posted_at.isoformat() if j.posted_at else None,
                "first_seen": j.first_seen.isoformat() if j.first_seen else None,
                "role_family": j.role_family,
                "seniority": j.seniority,
                "salary_min": j.salary_min,
                "salary_max": j.salary_max,
                "salary_currency": j.salary_currency,
                "salary_period": j.salary_period,
                "skills": skills_for_job,
                "snippet": (j.cleaned_text or "")[:280],
            }
        )
        texts.append(f"{j.title}\n{j.title}\n{j.cleaned_text or ''}")
    return Corpus(job_dicts, skill_names, sidx, idf, weights, required, texts)


def build_artifacts(session: Session, out_dir: Path | None = None) -> dict[str, Any]:
    from rank_bm25 import BM25Okapi
    from sklearn.feature_extraction.text import TfidfVectorizer

    from ml.analytics import compute_all_analytics

    settings = get_settings()
    out = out_dir or settings.artifacts_dir
    out.mkdir(parents=True, exist_ok=True)
    corpus = load_corpus_from_db(session)
    manifest: dict[str, Any] = {
        "built_at": datetime.now(UTC).isoformat(),
        "n_jobs_indexed": corpus.n_jobs,
        "n_skills": len(corpus.skill_names),
        "embedding_backend": None,
    }
    joblib.dump(corpus, out / "corpus.joblib")
    if corpus.n_jobs:
        tfidf = TfidfVectorizer(
            sublinear_tf=True,
            ngram_range=(1, 2),
            min_df=1,
            max_df=0.9,
            max_features=50_000,
            stop_words="english",
        )
        mat = tfidf.fit_transform(corpus.texts)
        joblib.dump({"vectorizer": tfidf, "matrix": mat}, out / "tfidf.joblib")
        bm25 = BM25Okapi([tokenize(t) for t in corpus.texts])
        joblib.dump(bm25, out / "bm25.joblib")
        manifest["embedding_backend"] = build_embeddings(corpus, out)
    else:
        log.warning("No matchable jobs yet; run collect + process first.")
    analytics = compute_all_analytics(session, corpus)
    (out / "analytics.json").write_text(json.dumps(analytics, default=str))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    log.info("Artifacts written to %s (%d jobs)", out, corpus.n_jobs)
    return manifest


def build_embeddings(corpus: Corpus, out: Path) -> str | None:
    settings = get_settings()
    if not settings.use_embeddings:
        return None
    from pipelines.skills.extract import load_sentence_model

    model = load_sentence_model(settings.embedding_model)
    if model is None:
        return None
    try:
        import faiss
    except ImportError:
        log.info("faiss not installed; embedding search disabled")
        return None
    docs = [t[:2000] for t in corpus.texts]
    vecs = model.encode(
        docs, batch_size=64, normalize_embeddings=True, show_progress_bar=False
    ).astype("float32")
    index = faiss.IndexFlatIP(vecs.shape[1])
    index.add(vecs)
    faiss.write_index(index, str(out / "embeddings.faiss"))
    return settings.embedding_model


def safe_log(x: float) -> float:
    return math.log(x) if x > 0 else 0.0
