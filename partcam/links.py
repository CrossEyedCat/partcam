"""Which parts of a set look alike: identical copies, mirrored twins, one shape in several sizes."""
import itertools
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


def cloud(v, f, n, seed):
    r = np.random.default_rng(seed)
    t = v[f].astype(float)
    a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    i = r.choice(len(t), n, p=a / a.sum())
    u = r.random((n, 2))
    u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]
    return t[i, 0] + (t[i, 1] - t[i, 0]) * u[:, :1] + (t[i, 2] - t[i, 0]) * u[:, 1:]


def icp(q, tree, b, rounds, keep):
    for _ in range(rounds):
        d, i = tree.query(q)
        w = d <= np.percentile(d, keep)
        x, y = q[w], b[i[w]]
        cx, cy = x.mean(0), y.mean(0)
        U, _, V = np.linalg.svd((x - cx).T @ (y - cy))
        D = np.diag([1, 1, np.sign(np.linalg.det(V.T @ U.T))])
        q = (q - cx) @ (V.T @ D @ U.T).T + cy
    return q, tree.query(q)[0]


def fits(A, B, mirror, tol):
    """Share of the points of A that stay further than tol from B after the best rigid move."""
    coarse = B[:6000]
    small, big = cKDTree(coarse), cKDTree(B)
    c = coarse.mean(0)
    A = (A - A.mean(0)) * ([1, 1, -1] if mirror else [1, 1, 1])
    ea, eb = (np.linalg.svd(x - x.mean(0), full_matrices=False)[2] for x in (A, coarse))
    best = None
    for pm in itertools.permutations(range(3)):
        for s in itertools.product((1, -1), repeat=3):
            R = eb.T @ (np.array(s)[:, None] * np.eye(3)[list(pm)]) @ ea
            if np.linalg.det(R) < 0:
                continue
            q, d = icp(A @ R.T + c, small, coarse, 6, 100)
            if best is None or d.mean() < best[0]:
                best = d.mean(), q
    d = icp(best[1], big, B, 25, 90)[1]
    return float((d > tol).mean())


def spread(v, f):
    """Area, and the spread of the surface along its three main directions in mm. Does not depend on how the part is turned."""
    t = v[f].astype(float)
    a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
    A, s = a.sum(), t.sum(1)
    m = (a[:, None] * s).sum(0) / 3 / A
    M = (np.einsum("n,nki,nkj->ij", a, t, t) + np.einsum("n,ni,nj->ij", a, s, s)) / 12 / A - np.outer(m, m)
    return float(A), np.sqrt(np.maximum(np.linalg.eigvalsh(M)[::-1], 0))


def compare(a, b, mesh):
    """'same', 'mirror', 'shape' or None for two entries of parts.json."""
    A, B = np.array(a["size"], float), np.array(b["size"], float)
    if (A <= 0).any() or (B <= 0).any():
        return None
    fill = [p["volume"] / np.prod(p["size"]) for p in (a, b)]
    alike = abs(fill[0] - fill[1]) <= 0.05 * max(fill)
    points = lambda k, n, seed: cloud(*mesh(k), n, seed)
    # the box can differ for the same part turned another way, area and spread cannot
    twin = abs(a["volume"] - b["volume"]) <= 0.05 * max(a["volume"], b["volume"])
    if twin:
        (ka, sa), (kb, sb) = spread(*mesh(a["k"])), spread(*mesh(b["k"]))
        twin = abs(ka - kb) <= 0.05 * max(ka, kb) and np.abs(sa - sb).max() <= 0.02 * sb[0] + 0.1
    if twin:
        Q = points(b["k"], 200_000, 1)
        noise = np.percentile(cKDTree(Q).query(points(b["k"], 5000, 2))[0], 99.5)
        P = points(a["k"], 2500, 4)
        for kind, m in (("same", False), ("mirror", True)):
            if fits(P, Q, m, noise + 0.25) < 0.003:
                return kind
    ratio = (A / B) / (A / B).max()
    if not alike or ratio.min() < 0.6 or np.abs(A - B).max() <= 0.7:
        return None
    # stretch both to the same box, then look for the same surface
    def boxed(k, n, seed):
        import trimesh

        v, f = mesh(k)
        T, e = trimesh.bounds.oriented_bounds(v)
        q = trimesh.transform_points(cloud(v, f, n, seed), T)
        return (q / np.maximum(e, 1e-6))[:, np.argsort(-e)]

    Q, P = boxed(b["k"], 150_000, 1), boxed(a["k"], 150_000, 4)
    t = cKDTree(Q)
    for s in itertools.product((1, -1), repeat=3):
        # both ways: a box also holds every surface of an open corner
        if (t.query(P[:3000] * s)[0] > 0.025).mean() < 0.01 and (cKDTree(P * s).query(Q[:3000])[0] > 0.025).mean() < 0.01:
            return "shape"
    return None


def find(folder, parts):
    """Adds same, mirror and shape (lists of indices) to every part."""
    cache = {}

    def mesh(k):
        if k not in cache:
            z = np.load(Path(folder) / "mesh" / f"{k}.npz")
            cache[k] = z["v"], z["f"]
        return cache[k]

    for p in parts:
        p.update(same=[], mirror=[], shape=[])
    for i, a in enumerate(parts):
        for j in range(i):
            kind = compare(a, parts[j], mesh)
            if kind:
                a[kind].append(j), parts[j][kind].append(i)
    return parts
