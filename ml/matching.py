"""Matching engine: six methods scored on the same job corpus, plus explanations.

Methods
  keyword    share of a job's skills the profile has (unweighted Jaccard-style coverage)
  tfidf      cosine similarity between profile text and job text (TF-IDF, 1-2 grams)
  bm25       Okapi BM25 with profile tokens as the query
  embedding  cosine similarity of sentence embeddings, searched with FAISS
  weighted   skill coverage where each skill weighs IDF x (1.0 required / 0.5 preferred),
             so matching a rare required skill counts far more than a common optional one
  ranker     LightGBM LambdaRank over all of the above; only available once trained on
             human ratings (see `skillmatch eval-match`)

The displayed "match %" is always the weighted coverage, because it is interpretable
("you cover 72% of this job's weighted skill requirements"). The method only decides order.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from core.config import get_settings
from core.logging import get_logger
from ml.corpus import Corpus, tokenize

log = get_logger(__name__)
METHODS = ["keyword", "tfidf", "bm25", "embedding", "weighted", "ranker"]
FEATURES = [
    "keyword",
    "tfidf",
    "bm25",
    "embedding",
    "weighted",
    "req_coverage",
    "n_missing_required",
    "n_job_skills",
]


@dataclass
class Profile:
    skills: list[str]
    text: str = ""

    @property
    def query_text(self) -> str:
        return self.text if self.text.strip() else " ".join(self.skills)


class MatchEngine:
    def __init__(self, artifacts_dir: Path | None = None) -> None:
        self.dir = artifacts_dir or get_settings().artifacts_dir
        self.corpus: Corpus | None = None
        self.tfidf: Any = None
        self.bm25: Any = None
        self.faiss_index: Any = None
        self.embed_model: Any = None
        self.ranker: Any = None
        self.manifest: dict[str, Any] = {}
        self.load()

    # ---------- loading ----------
    def load(self) -> None:
        d = self.dir
        if not (d / "corpus.joblib").exists():
            log.warning("No artifacts at %s; run `skillmatch build`", d)
            return
        self.corpus = joblib.load(d / "corpus.joblib")
        if (d / "manifest.json").exists():
            self.manifest = json.loads((d / "manifest.json").read_text())
        if (d / "tfidf.joblib").exists():
            self.tfidf = joblib.load(d / "tfidf.joblib")
        if (d / "bm25.joblib").exists():
            self.bm25 = joblib.load(d / "bm25.joblib")
        if (d / "embeddings.faiss").exists():
            try:
                import faiss

                from pipelines.skills.extract import load_sentence_model

                self.faiss_index = faiss.read_index(str(d / "embeddings.faiss"))
                self.embed_model = load_sentence_model(
                    self.manifest.get("embedding_backend") or get_settings().embedding_model
                )
            except ImportError:
                self.faiss_index = None
        if (d / "ranker.joblib").exists():
            self.ranker = joblib.load(d / "ranker.joblib")

    @property
    def ready(self) -> bool:
        return self.corpus is not None and self.corpus.n_jobs > 0

    def available_methods(self) -> list[str]:
        m = ["keyword", "weighted"]
        if self.tfidf:
            m.append("tfidf")
        if self.bm25:
            m.append("bm25")
        if self.faiss_index is not None and self.embed_model is not None:
            m.append("embedding")
        if self.ranker is not None:
            m.append("ranker")
        return m

    def default_method(self) -> str:
        return "ranker" if self.ranker is not None else "weighted"

    # ---------- signals ----------
    def _profile_vec(self, skills: list[str]) -> np.ndarray:
        assert self.corpus is not None
        v = np.zeros(len(self.corpus.skill_names))
        for s in skills:
            i = self.corpus.skill_index.get(s)
            if i is not None:
                v[i] = 1.0
        return v

    def signals(self, profile: Profile) -> dict[str, np.ndarray]:
        assert self.corpus is not None
        c = self.corpus
        p = self._profile_vec(profile.skills)
        binary = (c.weights > 0).astype(float)
        n_job = np.asarray(binary.sum(axis=1)).ravel()
        n_match = binary @ p
        total_w = np.asarray(c.weights.sum(axis=1)).ravel()
        match_w = c.weights @ p
        n_req = np.asarray(c.required.sum(axis=1)).ravel()
        req_match = c.required @ p
        out: dict[str, np.ndarray] = {
            "keyword": np.divide(n_match, n_job, out=np.zeros_like(n_match), where=n_job > 0),
            "weighted": np.divide(match_w, total_w, out=np.zeros_like(match_w), where=total_w > 0),
            "req_coverage": np.divide(
                req_match, n_req, out=np.ones_like(req_match), where=n_req > 0
            ),
            "n_missing_required": n_req - req_match,
            "n_job_skills": n_job,
        }
        q = profile.query_text
        if self.tfidf:
            qv = self.tfidf["vectorizer"].transform([q])
            out["tfidf"] = (self.tfidf["matrix"] @ qv.T).toarray().ravel()
        else:
            out["tfidf"] = np.zeros(c.n_jobs)
        if self.bm25:
            raw = np.asarray(self.bm25.get_scores(tokenize(q)[:200]))
            out["bm25"] = raw / raw.max() if raw.max() > 0 else raw
        else:
            out["bm25"] = np.zeros(c.n_jobs)
        if self.faiss_index is not None and self.embed_model is not None:
            qe = self.embed_model.encode([q[:2000]], normalize_embeddings=True).astype("float32")
            sims, idx = self.faiss_index.search(qe, c.n_jobs)
            emb = np.zeros(c.n_jobs)
            emb[idx[0]] = sims[0]
            out["embedding"] = emb
        else:
            out["embedding"] = np.zeros(c.n_jobs)
        return out

    def feature_matrix(self, sig: dict[str, np.ndarray]) -> np.ndarray:
        return np.column_stack([sig[f] for f in FEATURES])

    def scores(self, profile: Profile, method: str) -> tuple[np.ndarray, dict[str, np.ndarray]]:
        sig = self.signals(profile)
        if method == "ranker":
            if self.ranker is None:
                raise ValueError("ranker not trained yet")
            return np.asarray(self.ranker.predict(self.feature_matrix(sig))), sig
        if method not in sig:
            raise ValueError(f"unknown method {method}")
        return sig[method], sig

    # ---------- public API ----------
    def match(
        self,
        profile: Profile,
        method: str | None = None,
        top_k: int = 20,
        role_family: str | None = None,
        remote_only: bool = False,
    ) -> list[dict[str, Any]]:
        if not self.ready:
            return []
        assert self.corpus is not None
        method = method or self.default_method()
        if method not in self.available_methods():
            method = self.default_method()
        score, sig = self.scores(profile, method)
        mask = np.ones(self.corpus.n_jobs, dtype=bool)
        if role_family:
            mask &= np.array([j["role_family"] == role_family for j in self.corpus.jobs])
        if remote_only:
            mask &= np.array([bool(j["is_remote"]) for j in self.corpus.jobs])
        # Jobs with no extracted skills cannot be explained; rank them last.
        mask_score = np.where(mask, score, -np.inf)
        order = np.argsort(-mask_score, kind="stable")[:top_k]
        results = []
        for i in order:
            if not np.isfinite(mask_score[i]):
                break
            results.append(self.explain(int(i), profile, sig, method, float(score[i])))
        return results

    def explain(
        self, i: int, profile: Profile, sig: dict[str, np.ndarray], method: str, raw_score: float
    ) -> dict[str, Any]:
        assert self.corpus is not None
        job = self.corpus.jobs[i]
        have = set(profile.skills)
        idf = self.corpus.idf
        sidx = self.corpus.skill_index

        def rarity(name: str) -> float:
            return float(idf[sidx[name]]) if name in sidx else 0.0

        matched = sorted(
            [s for s in job["skills"] if s["name"] in have],
            key=lambda s: (-s["required"], -rarity(s["name"])),
        )
        missing = sorted(
            [s for s in job["skills"] if s["name"] not in have],
            key=lambda s: (-s["required"], -rarity(s["name"])),
        )
        n_req = sum(s["required"] for s in job["skills"])
        n_req_hit = sum(s["required"] for s in matched)
        reasons: list[str] = []
        if n_req:
            reasons.append(f"You have {n_req_hit} of {n_req} required skills.")
        rare = [s["name"] for s in matched if rarity(s["name"]) >= np.median(idf) + 0.5][:3]
        if rare:
            reasons.append("Matches less common skills that weigh more: " + ", ".join(rare) + ".")
        miss_req = [s["name"] for s in missing if s["required"]][:3]
        if miss_req:
            reasons.append("Missing required: " + ", ".join(miss_req) + ".")
        if sig["embedding"][i] > 0 or sig["tfidf"][i] > 0:
            best = "embedding" if sig["embedding"][i] > 0 else "tfidf"
            pct = float((sig[best] <= sig[best][i]).mean() * 100)
            if pct >= 90:
                reasons.append(
                    f"Your profile text is closer to this posting than to {pct:.0f}% of jobs."
                )
        if not job["skills"]:
            reasons.append(
                "No skills could be extracted from this posting, so the score is text-only."
            )
        return {
            "job": {k: v for k, v in job.items() if k != "skills"},
            "match_percent": round(float(sig["weighted"][i]) * 100, 1),
            "rank_score": round(raw_score, 4),
            "method": method,
            "matched_skills": matched,
            "missing_skills": missing,
            "reasons": reasons,
            "signals": {
                k: round(float(sig[k][i]), 4)
                for k in ("keyword", "weighted", "tfidf", "bm25", "embedding", "req_coverage")
            },
        }
