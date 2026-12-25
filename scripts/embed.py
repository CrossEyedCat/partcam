"""Compute descriptors of one image list once: runs/emb/<part>_<input>_<size>.npz. CPU only, low priority.

    python scripts/embed.py <render|dev|test|aux> <asis|grey|black> <size> [weights] [tag]
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, ".")
from partrec.cpu import be_nice

part, how, size = sys.argv[1], sys.argv[2], int(sys.argv[3])
threads = be_nice()
import cv2
import numpy as np
import torch

from partrec import data, encoder, images

torch.set_num_threads(threads)
cv2.setNumThreads(min(4, threads))
paths, y = data.items(part)
weights = sys.argv[4] if len(sys.argv) > 4 else encoder.WEIGHTS
tag = f"_{sys.argv[5]}" if len(sys.argv) > 5 else ""
m = encoder.build(weights)
fill = {"asis": 128, "grey": 128, "black": 0}[how]
t0, D, empty = time.time(), {}, 0
for i in range(0, len(paths), 16):
    b = []
    for p in paths[i : i + 16]:
        im = images.load(p)
        k = None if how == "asis" else images.render_mask(im) if part == "render" else images.cutout(im)
        empty += k is not None and not k.any()
        b.append(images.square(im, size, k, fill=fill))
    for n, v in encoder.describe(m, encoder.to_tensor(b)).items():
        D.setdefault(n, []).append(v)
Path("runs/emb").mkdir(parents=True, exist_ok=True)
np.savez(f"runs/emb/{part}_{how}_{size}{tag}.npz", y=np.array(y), files=np.array([f"{p.parent.name}/{p.name}" for p in paths]), **{n: np.concatenate(v) for n, v in D.items()})
print(f"{part} {how} {size}: {len(paths)} images, {time.time() - t0:.0f} s, {threads} threads, no part found in {empty}")
