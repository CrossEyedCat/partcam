"""Fixed splits, metrics and confidence intervals. See docs/PROTOCOL.md; do not change after results exist."""
import random

import numpy as np

SEED = 20261225
DEV_PER_OBJECT = 3
VIEWS = (1, 2, 3, 4, 6)


def split(photos: dict[str, list[str]]) -> tuple[dict, dict]:
    """{object: [file names]} -> (development, test), independent of file system order."""
    dev, test = {}, {}
    for k in sorted(photos):
        f = sorted(photos[k])
        random.Random(f"{SEED}:{k}").shuffle(f)
        dev[k], test[k] = sorted(f[:DEV_PER_OBJECT]), sorted(f[DEV_PER_OBJECT:])
    return dev, test


def rank_of_truth(scores: np.ndarray, truth: np.ndarray) -> np.ndarray:
    """0 = first. A tie counts against the method."""
    s = scores[np.arange(len(truth)), truth][:, None]
    return (scores >= s).sum(1) - 1


def subsets(truth: np.ndarray, n: int, draws: int = 200, seed: int = SEED):
    """Random n-photo groups per object: index array (groups, n) and the object of each group."""
    r = np.random.default_rng([seed, n])
    G, T = [], []
    for t in np.unique(truth):
        ix = np.flatnonzero(truth == t)
        if len(ix) < n:
            continue
        g = ix[:, None] if n == 1 else np.stack([r.choice(ix, n, replace=False) for _ in range(draws)])
        G.append(g)
        T.append(np.full(len(g), t))
    return np.concatenate(G), np.concatenate(T)


def group_scores(scores: np.ndarray, groups: np.ndarray) -> np.ndarray:
    return scores[groups].mean(1)


def bootstrap(num: np.ndarray, den: np.ndarray, obj: np.ndarray, n: int = 10000, seed: int = SEED):
    """Ratio sum(num) / sum(den) with a 95 % interval, resampling whole objects."""
    ids, inv = np.unique(obj, return_inverse=True)
    a, b = np.bincount(inv, num.astype(float)), np.bincount(inv, den.astype(float))
    w = np.random.default_rng(seed).multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=n)
    A, B = w @ a, w @ b
    v = A[B > 0] / B[B > 0]
    if b.sum() == 0:
        return float("nan"), float("nan"), float("nan")
    lo, hi = np.percentile(v, [2.5, 97.5])
    return float(a.sum() / b.sum()), float(lo), float(hi)


def signals(scores: np.ndarray) -> dict[str, np.ndarray]:
    p = -np.partition(-scores, 1, axis=1)
    return {"best": p[:, 0], "gap": p[:, 0] - p[:, 1]}


def pick_threshold(sig: np.ndarray, right: np.ndarray, precision: float = 0.98) -> tuple[float, float]:
    """Lowest threshold whose accepted answers reach the precision. Returns (threshold, coverage)."""
    o = np.argsort(-sig, kind="stable")
    s, ok = sig[o], np.cumsum(right[o]) / np.arange(1, len(o) + 1)
    last = np.append(s[1:] != s[:-1], True)  # a threshold cannot separate equal signals
    good = np.flatnonzero((ok >= precision) & last)
    if not len(good):
        return float("inf"), 0.0
    return float(s[good[-1]]), float((good[-1] + 1) / len(o))
