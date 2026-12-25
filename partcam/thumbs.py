"""Pictures of the parts for the app: a light grey part on a clear background. CPU only."""
import io

import numpy as np
from PIL import Image
from scipy import ndimage

from .render import Part, rot_to, rot_z

N = 640  # drawn, then halved


def picture(folder, info, out=320, points=2_500_000) -> tuple[bytes, float]:
    """(webp, millimetres shown across the picture)"""
    p = Part(folder, info)
    n0 = p.rest[0, :3]
    O = rot_to(n0 / np.linalg.norm(n0), np.array([0, 0, -1.0]))
    v = p.v.astype(float) @ O.T
    q = v[:, :2] - v[:, :2].mean(0)
    ax = np.linalg.svd(q[:: max(1, len(q) // 20000)], full_matrices=False)[2][0]
    v = v @ rot_z(-np.arctan2(ax[1], ax[0]) + np.radians(28)).T
    t = v[p.f]
    c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    a = np.linalg.norm(c, axis=1)
    r = np.random.default_rng(0)
    i = r.choice(len(t), points, p=a / a.sum())
    u = r.random((points, 2))
    m = u.sum(1) > 1
    u[m] = 1 - u[m]
    w = t[i, 0] + (t[i, 1] - t[i, 0]) * u[:, :1] + (t[i, 2] - t[i, 0]) * u[:, 1:]
    n = (c / np.maximum(a, 1e-12)[:, None])[i]
    e = np.radians(38)
    X, Y, Z = np.array([1.0, 0, 0]), np.array([0, np.sin(e), np.cos(e)]), np.array([0, -np.cos(e), np.sin(e)])
    P = np.stack([w @ X, w @ Y, w @ Z], 1)
    lo, hi = P[:, :2].min(0), P[:, :2].max(0)
    span = float((hi - lo).max()) * 1.08
    g = ((P[:, :2] - (lo + hi) / 2) / span + 0.5) * N
    ix, iy = g[:, 0].astype(int).clip(0, N - 1), (N - 1 - g[:, 1]).astype(int).clip(0, N - 1)
    k = iy * N + ix
    o = np.argsort(P[:, 2], kind="stable")
    depth, who = np.full(N * N, -np.inf), np.full(N * N, -1)
    who[k[o]] = o  # the last one written is the nearest
    on = who >= 0
    depth[on] = P[who[on], 2]
    depth, on, who = depth.reshape(N, N), on.reshape(N, N), who.reshape(N, N)
    # a gap between samples shows the back wall: take the nearest neighbour when it is clearly in front of the pixel
    for _ in range(2):
        d3 = ndimage.maximum_filter(np.where(on, depth, -1e9), 3)
        solid = ndimage.binary_closing(on, iterations=1) | on
        weak = solid & (~on | (depth < ndimage.median_filter(np.where(on, depth, d3), 3) - span / N * 6))
        iy2, ix2 = np.nonzero(weak)
        for y, x in zip(iy2, ix2):
            y0, x0 = max(0, y - 1), max(0, x - 1)
            j = np.argmax(np.where(on, depth, -1e9)[y0 : y + 2, x0 : x + 2])
            b = (y0 + j // (min(x + 2, N) - x0), x0 + j % (min(x + 2, N) - x0))
            if on[b]:
                depth[y, x], who[y, x] = depth[b], who[b]
        on = who >= 0
    nn = n[who.clip(0)]
    nn = np.where((nn @ Z)[..., None] < 0, -nn, nn)
    light = lambda x, y, z: np.clip(nn @ (np.array([x, y, z]) / np.linalg.norm([x, y, z])), 0, 1)
    shade = 0.56 + 0.36 * light(-0.55, -0.5, 1.0) + 0.10 * light(0.9, -0.6, 0.35)
    # corners and holes are darker: compare with the depth around
    D, occ = np.where(on, depth, np.nan), np.zeros((N, N))
    for s in (4, 9, 18):
        f = np.where(on, D, 0)
        mean = ndimage.uniform_filter(f, 2 * s + 1) / np.maximum(ndimage.uniform_filter(on.astype(float), 2 * s + 1), 1e-3)
        occ += np.clip((mean - f) / (span / N * s * 1.6), 0, 1)
    shade = np.clip(shade * (1 - 0.17 * occ), 0, 1)
    rgb = np.array([246, 246, 242]) * shade[..., None]
    A = np.dstack([rgb * on[..., None], on * 255.0])
    im = A.reshape(out, N // out, out, N // out, 4).mean((1, 3))
    al = np.maximum(im[..., 3:], 1) / 255
    im[..., :3] = im[..., :3] / al
    b = io.BytesIO()
    Image.fromarray(im.clip(0, 255).astype(np.uint8), "RGBA").save(b, "WEBP", quality=82, method=6)
    return b.getvalue(), round(span, 1)
