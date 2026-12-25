"""Scores of a trained classifier in the format of partcam.evaluate.

    python -m partcam.classify <model.pt> <tag> <render-free part: dev|test|aux> [cpu|cuda]
"""
import sys
from pathlib import Path

import numpy as np
import torch

ZOOM, FLOOR = (1, 0.72, 0.5, 0.34), np.log(3e-4)

from . import data, encoder, images, train


@torch.inference_mode()
def classify(weights, tag, part, dev="cpu"):
    z = torch.load(weights, weights_only=True)
    m = train.network(len(z["parts"]) + 1, pretrained=False)
    m.load_state_dict(z["model"])
    m.eval().to(dev)
    objs = data.objects()
    col = [z["parts"].index(o) for o in objs]  # library order of the evaluation set
    paths, y = data.items(part)
    Path("runs/scores").mkdir(parents=True, exist_ok=True)
    for how, fill in (("asis", 128), ("zoom", 128), ("grey", 128), ("black", 0)):
        out = []
        for i in range(0, len(paths), 32):
            b = []
            for p in paths[i : i + 32]:
                im = images.load(p)
                if how == "zoom":
                    h, w = im.shape[:2]
                    for s in (int(min(h, w) * z) for z in ZOOM):
                        y0, x0 = (h - s) // 2, (w - s) // 2
                        b.append(images.square(im[y0 : y0 + s, x0 : x0 + s], z["input"]))
                else:
                    b.append(images.square(im, z["input"], images.cutout(im) if how in ("grey", "black") else None, fill=fill))
            p = m(encoder.to_tensor(b).to(dev)).float().softmax(1).cpu()[:, col]
            if how == "zoom":
                p = p.view(-1, len(ZOOM), len(col))
                p = p[torch.arange(len(p)), p.max(2)[0].argmax(1)]
            out.append((p / p.sum(1, keepdim=True).clamp_min(1e-9)).log().clamp_min(FLOOR).numpy())
        np.savez(f"runs/scores/{tag}_{part}_{how}.npz", s=np.concatenate(out), y=np.array(y))


if __name__ == "__main__":
    classify(*sys.argv[1:5])
