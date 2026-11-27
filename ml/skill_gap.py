"""Skill-gap recommender: which skill would make you eligible for the most extra jobs?

Eligibility rule (documented, adjustable): you are "eligible" for a job when your skills
cover at least `threshold` of that job's *required* skill weight (IDF-weighted; if a job
lists no required skills, all of its skills count). Default threshold 0.6.

Two rankings are returned:
  marginal  for every missing skill, the number of extra jobs that skill alone unlocks
  path      a greedy sequence: add the best skill, recompute, repeat; shows cumulative jobs
Greedy is the standard approximation for this coverage-style problem; it is not
guaranteed optimal, but each step is exactly computed from the real job corpus.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from ml.corpus import Corpus

MIN_JOBS_FOR_CONFIDENCE = 30


def _requirement_matrix(corpus: Corpus, rows: np.ndarray) -> np.ndarray:
    w = corpus.weights[rows].toarray()
    req = corpus.required[rows].toarray() > 0
    has_req = req.any(axis=1)
    # Jobs with required skills: only required skills count. Otherwise all skills count.
    return np.where(has_req[:, None], w * req, w)


def skill_gap(
    corpus: Corpus,
    profile_skills: list[str],
    role_family: str | None,
    threshold: float = 0.6,
    top_n: int = 15,
    path_len: int = 6,
) -> dict[str, Any]:
    rows = np.array(
        [
            i
            for i, j in enumerate(corpus.jobs)
            if role_family is None or j["role_family"] == role_family
        ],
        dtype=int,
    )
    base = {
        "role_family": role_family,
        "threshold": threshold,
        "jobs_considered": len(rows),
        "low_sample_warning": len(rows) < MIN_JOBS_FOR_CONFIDENCE,
    }
    if len(rows) == 0:
        return {**base, "eligible_now": 0, "marginal": [], "path": []}
    w = _requirement_matrix(corpus, rows)
    total = w.sum(axis=1)
    valid = total > 0
    w, total = w[valid], total[valid]
    base["jobs_considered"] = int(valid.sum())
    have = np.zeros(w.shape[1], dtype=bool)
    for s in profile_skills:
        if s in corpus.skill_index:
            have[corpus.skill_index[s]] = True

    def eligible(mask: np.ndarray) -> np.ndarray:
        return (w[:, mask].sum(axis=1) / total) >= threshold

    def gains(mask: np.ndarray) -> np.ndarray:
        covered = w[:, mask].sum(axis=1)
        not_yet = covered / total < threshold
        need = threshold * total - covered  # extra weight each job still needs
        # skill s unlocks job j if j not yet eligible and w[j, s] >= need[j]
        unlock = (w >= need[:, None] - 1e-9) & not_yet[:, None] & (w > 0)
        g = unlock.sum(axis=0)
        g[mask] = 0
        return g

    now = int(eligible(have).sum())
    demand = (w > 0).sum(axis=0)
    g = gains(have)
    order = np.argsort(-g, kind="stable")
    marginal = [
        {
            "skill": corpus.skill_names[s],
            "jobs_unlocked": int(g[s]),
            "jobs_requiring": int(demand[s]),
        }
        for s in order[:top_n]
        if g[s] > 0
    ]
    path, mask, cumulative = [], have.copy(), now
    for _ in range(path_len):
        gg = gains(mask)
        best = int(np.argmax(gg))
        if gg[best] <= 0:
            break
        mask[best] = True
        new_total = int(eligible(mask).sum())
        path.append(
            {
                "skill": corpus.skill_names[best],
                "jobs_unlocked": new_total - cumulative,
                "cumulative_eligible": new_total,
            }
        )
        cumulative = new_total
    return {**base, "eligible_now": now, "marginal": marginal, "path": path}
