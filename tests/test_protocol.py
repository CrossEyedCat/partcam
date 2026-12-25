import numpy as np

from partrec import protocol as P


def test_split_is_stable_and_disjoint():
    ph = {"a": [f"{i}.jpg" for i in range(10)], "b": [f"{i}.jpg" for i in range(9)]}
    d, t = P.split(ph)
    d2, _ = P.split({k: v[::-1] for k, v in reversed(ph.items())})
    assert d == d2 and all(len(d[k]) == 3 and not set(d[k]) & set(t[k]) and len(d[k]) + len(t[k]) == len(ph[k]) for k in ph)


def test_rank_counts_ties_against_the_method():
    s = np.array([[1.0, 1.0, 0.0], [0.1, 0.9, 0.2]])
    assert P.rank_of_truth(s, np.array([0, 1])).tolist() == [1, 0]


def test_subsets_hold_distinct_photos_of_one_object():
    t = np.array([0] * 5 + [1] * 2)
    g, o = P.subsets(t, 3, draws=20)
    assert set(o) == {0} and all(len(set(x)) == 3 for x in g.tolist()) and (t[g] == 0).all()


def test_threshold_reaches_precision():
    sig = np.array([5, 4, 3, 2, 1.0])
    right = np.array([1, 1, 1, 0, 1])
    assert P.pick_threshold(sig, right) == (3.0, 0.6)
    assert P.pick_threshold(np.ones(4), np.array([1, 1, 1, 0]))[1] == 0


def test_bootstrap_interval_holds_the_mean():
    r = np.random.default_rng(0)
    o = np.repeat(np.arange(40), 7)
    x = r.random(280) < 0.8
    m, lo, hi = P.bootstrap(x, np.ones(280), o, 2000)
    assert lo < m < hi and abs(m - x.mean()) < 1e-12
