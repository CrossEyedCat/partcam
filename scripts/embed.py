"""Compute descriptors of one image list once: runs/emb/<part>_<input>_<size><tag>.npz

    python scripts/embed.py <render|own|dev|test|aux> <asis|grey|black> <size> [cpu|cuda] [weights] [tag]

"own" is the library made from our renders (runs/tp_r_*.npy). On CPU it runs at the lowest priority on half of the threads.
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, ".")
from partrec.cpu import be_nice

part, how, size = sys.argv[1], sys.argv[2], int(sys.argv[3])
dev = sys.argv[4] if len(sys.argv) > 4 else "cpu"
threads = be_nice() if dev == "cpu" else 8
import cv2
import numpy as np
import torch
import torch.nn.functional as F

from partrec import data, device, encoder, images

torch.set_num_threads(threads)
cv2.setNumThreads(1)
if dev == "cuda":
    device.pick("cuda", 3, 30)
weights = sys.argv[5] if len(sys.argv) > 5 else encoder.WEIGHTS
tag = f"_{sys.argv[6]}" if len(sys.argv) > 6 else ""
m = encoder.build(weights).to(dev)
fill = {"asis": 128, "grey": 128, "black": 0}[how]


def photo(p):
    im = images.load(p)
    k = None if how == "asis" else images.render_mask(im) if part == "render" else images.cutout(im)
    return images.square(im, size, k, fill=fill), k is not None and not k.any()


def own_batches(B=128):
    """A light part, cropped like a cut-out photo, on white (as is) or on the fill."""
    X = np.load("runs/tp_r_x.npy", mmap_mode="r")
    back = 255 if how == "asis" else fill
    def one(x):
        a = x.astype(np.float32) / 255
        g = np.clip(0.85 * (0.6 * a[..., 0] + 0.5 * a[..., 1]), 0, 1) ** (1 / 2.2) * 255
        k = (a[..., 3] > 0.5).astype(np.uint8)
        im = np.where(k[..., None] > 0, g[..., None], back).astype(np.uint8).repeat(3, -1)
        return images.square(im, size, k, margin=0.3 if how == "asis" else 0.12, fill=back)
    with ThreadPoolExecutor(threads) as ex:
        for i in range(0, len(X), B):
            yield list(ex.map(one, X[i : i + B]))


t0, D, empty = time.time(), {}, 0
if part == "own":
    ix = {o: i for i, o in enumerate(data.objects())}
    names = [ix[p["k"]] for p in json.loads(Path("runs/tp/parts.json").read_text())]
    y = [names[i] for i in np.load("runs/tp_r_y.npy")[:, 0]]
    batches = own_batches()
else:
    paths, y = data.items(part)
    def photo_batches(B=16 if dev == "cpu" else 64):
        global empty
        with ThreadPoolExecutor(threads) as ex:
            for i in range(0, len(paths), B):
                r = list(ex.map(photo, paths[i : i + B]))
                empty += sum(e for _, e in r)
                yield [im for im, _ in r]
    batches = photo_batches()
for b in batches:
    for n, v in encoder.describe(m, encoder.to_tensor(b).to(dev)).items():
        D.setdefault(n, []).append(v)
Path("runs/emb").mkdir(parents=True, exist_ok=True)
np.savez(f"runs/emb/{part}_{how}_{size}{tag}.npz", y=np.array(y), **{n: np.concatenate(v) for n, v in D.items()})
print(f"{part} {how} {size}{tag}: {len(y)} images, {time.time() - t0:.0f} s on {dev}, no part found in {empty}", flush=True)
