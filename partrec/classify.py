"""Scores of a trained classifier in the format of partrec.evaluate.

    python -m partrec.classify <model.pt> <tag> <render-free part: dev|test|aux> [cpu|cuda]
"""
import sys
from pathlib import Path

import numpy as np
import torch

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
    for how, fill in (("asis", 128), ("grey", 128), ("black", 0)):
        out = []
        for i in range(0, len(paths), 32):
            b = []
            for p in paths[i : i + 32]:
                im = images.load(p)
                b.append(images.square(im, z["input"], None if how == "asis" else images.cutout(im), fill=fill))
            out.append(m(encoder.to_tensor(b).to(dev)).float().cpu()[:, col].log_softmax(1).numpy())
        np.savez(f"runs/scores/{tag}_{part}_{how}.npz", s=np.concatenate(out), y=np.array(y))


if __name__ == "__main__":
    classify(*sys.argv[1:5])
