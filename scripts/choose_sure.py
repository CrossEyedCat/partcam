"""Choose how large the gap must be before the app says "Sure". Development photos only.

Every group of 1, 2 or 3 development photos of a part goes through partcam.evidence like photos in the app. An answer
that is no part of the same twin group counts as wrong, "no part seen" as not sure. The rule: the smallest gap in steps of 0.5
from which on at least 98.5 % of the accepted answers are right (gaps that
accept under a quarter of the groups are skipped, one error there moves the share too much). The target for new photos is 98 %; the half point is a margin,
because the first thresholds, chosen at exactly 98 %, gave 96 to 97 % on the test photos.

    python scripts/choose_sure.py <looks.npz: z, e, y> <pack> [out.json]
"""
import itertools
import json
import sys

import numpy as np

sys.path.insert(0, ".")
from partcam import evidence, pack


def groups(y, n):
    for t in np.unique(y):
        for g in itertools.combinations(np.flatnonzero(y == t), n):
            yield t, g


def run(z, e, y, parts, n, sure, most=None, seed=0):
    """(object, right, state, gap, views, top five right) of every group, or of `most` random groups per object."""
    out, r = [], np.random.default_rng([seed, n])
    for t in np.unique(y):
        ix = np.flatnonzero(y == t)
        if len(ix) < n:
            continue
        G = list(itertools.combinations(ix, n)) if most is None else [r.choice(ix, n, replace=False) for _ in range(most)]
        for g in G:
            E = evidence.Evidence(parts, sure)
            for i in g:
                E.look(list(zip(z[i], e[i])))
            a = E.answer()
            if a is None:
                out.append((t, False, "none", 0.0, 0, False))
                continue
            five = set(np.argsort(-E.posterior(), kind="stable")[:5].tolist())
            out.append((t, bool(t in E.twins(a["top"])), a["state"], a["gap"], a["views"], bool(t in five)))
    return out


if __name__ == "__main__":
    d, (info, _) = np.load(sys.argv[1]), pack.read(sys.argv[2])
    never = {str(k): 1e9 for k in (1, 2, 3)}
    sure = {}
    for n in (1, 2, 3):
        R = run(d["z"], d["e"], d["y"], info["parts"], n, never)
        ok, gap = np.array([r[1] for r in R]), np.array([r[3] for r in R])
        print(f"{n} photo(s): {len(R)} groups, right {ok.mean():.3f}, no part seen {sum(r[2] == 'none' for r in R)}, views after merging {np.mean([r[4] for r in R]):.2f}")
        good = True
        for th in np.arange(7, 1.9, -0.5):
            s = gap >= th
            p = ok[s].mean() if s.any() else 1.0
            good = good and (p >= 0.985 or s.mean() < 0.25)
            if good and s.mean() >= 0.25:
                sure[str(n)] = float(th)
            print(f"   gap {th:.1f}: accepted {s.sum():4d} ({s.mean():.3f}), wrong {(s & ~ok).sum()}, right {p:.4f}")
    print(sure)
    if len(sys.argv) > 3:
        open(sys.argv[3], "w").write(json.dumps(sure))
