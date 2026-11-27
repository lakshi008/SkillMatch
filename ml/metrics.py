"""Ranking and extraction metrics (pure functions, unit-tested)."""

from __future__ import annotations

import math
from collections.abc import Sequence


def dcg(rels: Sequence[float], k: int) -> float:
    return sum((2**r - 1) / math.log2(i + 2) for i, r in enumerate(rels[:k]))


def ndcg_at_k(ranked_rels: Sequence[float], k: int = 10) -> float:
    ideal = dcg(sorted(ranked_rels, reverse=True), k)
    return dcg(ranked_rels, k) / ideal if ideal > 0 else 0.0


def mrr(ranked_rels: Sequence[float], threshold: float = 1.0) -> float:
    for i, r in enumerate(ranked_rels):
        if r >= threshold:
            return 1.0 / (i + 1)
    return 0.0


def precision_at_k(ranked_rels: Sequence[float], k: int, threshold: float = 1.0) -> float:
    top = ranked_rels[:k]
    return sum(1 for r in top if r >= threshold) / k if k else 0.0


def prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f
