"""Remove models from a training set whose geometry matches a ThingiPrint object in any scale, also mirrored.

    python scripts/drop_copies.py runs/ft runs/tp
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, ".")
from partcam import links


def mesh(folder, k, scale=1.0):
    z = np.load(Path(folder) / "mesh" / f"{k}.npz")
    return z["v"] * scale, z["f"]


def check(job):
    folder, a, ref, b, s = job
    c = dict(a, k="candidate", size=[x * s for x in a["size"]], volume=a["volume"] * s**3)
    kind = links.compare(c, b, lambda k: mesh(folder, a["k"], s) if k == "candidate" else mesh(ref, k))
    return a["k"], b["k"], kind


def spreads(folder, P):
    with ProcessPoolExecutor(6) as ex:
        return list(ex.map(one, [folder] * len(P), [p["k"] for p in P], chunksize=16))


def one(folder, k):
    return links.spread(*mesh(folder, k))


if __name__ == "__main__":
    folder, ref = sys.argv[1:3]
    A, B = (json.loads((Path(f) / "parts.json").read_text()) for f in (folder, ref))
    SA, SB, jobs = spreads(folder, A), spreads(ref, B), []
    for a, (ka, sa) in zip(A, SA):
        for b, (kb, sb) in zip(B, SB):
            if sa[0] <= 0 or min(a["size"]) <= 0:
                continue
            s = sb[0] / sa[0]  # bring both to one scale
            if np.abs(sa * s - sb).max() < 0.03 * sb[0] and abs(ka * s * s - kb) < 0.05 * kb:
                jobs.append((folder, a, ref, b, s))
    print(len(jobs), "pairs of similar proportions", flush=True)
    with ProcessPoolExecutor(6) as ex:
        hit = [r for r in ex.map(check, jobs, chunksize=4) if r[2] in ("same", "mirror", "shape")]
    for h in hit:
        print(*h)
    bad = {h[0] for h in hit}
    keep = [a for a in A if a["k"] not in bad]
    (Path(folder) / "parts.json").write_text(json.dumps(keep, indent=0))
    print(len(bad), "removed,", len(keep), "left")
