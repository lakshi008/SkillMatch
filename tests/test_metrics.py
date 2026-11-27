import math

from ml.metrics import mrr, ndcg_at_k, precision_at_k, prf


def test_ndcg_perfect_and_reversed() -> None:
    assert ndcg_at_k([2, 1, 0], 10) == 1.0
    assert 0 < ndcg_at_k([0, 1, 2], 10) < 1


def test_ndcg_all_zero() -> None:
    assert ndcg_at_k([0, 0], 10) == 0.0


def test_mrr_and_precision() -> None:
    assert mrr([0, 0, 2]) == 1 / 3
    assert precision_at_k([2, 0, 1, 0], 4) == 0.5


def test_prf() -> None:
    p, r, f = prf(8, 2, 8)
    assert math.isclose(p, 0.8) and math.isclose(r, 0.5) and math.isclose(f, 2 * 0.4 / 1.3)
