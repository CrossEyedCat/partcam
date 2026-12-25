import numpy as np

from partrec import evaluate as E


def test_matching_rules():
    lib = np.array([[1, 0], [0, 1], [0.6, 0.8], [0.8, 0.6]], float)
    y = np.array([0, 0, 1, 1])
    q = np.array([[1, 0.0]])
    assert E.retrieval_scores(q, lib, y, "best").argmax() == 0
    assert np.allclose(E.retrieval_scores(q, lib, y, "best"), [[1, 0.8]])
    assert np.allclose(E.retrieval_scores(q, lib, y, "mean"), [[0.5**0.5, 0.5**0.5]])


def test_measure_on_a_perfect_method():
    y = np.repeat(np.arange(6), 7)
    s = np.eye(6)[y]
    th = E.thresholds(s, y)
    rows = E.measure(s, y, {str(k): v for k, v in th.items()})
    assert [r["photos"] for r in rows] == [1, 2, 3, 4, 6]
    assert all(r["top1"] == (1, 1, 1) and r["precision"][0] == 1 and r["coverage"][0] == 1 for r in rows)
