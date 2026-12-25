"""One-time contrastive fine-tuning of DINOv2 ViT-S/14 on unrelated models, so that new parts need no training.

Two different renders of one object are a positive pair: one photo-like (random background, light, blur, fingers), one clean like
the library. All other objects in the batch are negatives. Evaluation objects must not be in the training folder; `--exclude`
takes a JSON list of names and the run stops if one of them is found.

    python -m partcam.finetune <parts folder> <render prefix> <out.pt> --exclude data/thingiprint/allowed_objects.json
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from . import device, encoder
from .augment import MEAN, STD, Augment, backgrounds


def clean(x: torch.Tensor, size: int) -> torch.Tensor:
    """Library look: grey part on a flat background."""
    x = x.permute(0, 3, 1, 2).float() / 255
    m = x[:, 3:4]
    im = (0.85 * (0.6 * x[:, :1] + 0.5 * x[:, 1:2])).clamp(0, 1) ** (1 / 2.2) * m + 0.5 * (1 - m)
    im = F.interpolate(im.expand(-1, 3, -1, -1), (size, size), mode="bilinear", antialias=True)
    v = lambda t: torch.tensor(t, device=x.device).view(1, 3, 1, 1)
    return (im - v(MEAN)) / v(STD)


def info_nce(a, b, temperature=0.07):
    z = F.normalize(a.float(), dim=1) @ F.normalize(b.float(), dim=1).T / temperature
    t = torch.arange(len(z), device=z.device)
    return (F.cross_entropy(z, t) + F.cross_entropy(z.T, t)) / 2


def finetune(folder, prefix, out, dev="cuda", exclude=(), blocks=4, steps=4000, batch=None, lr=2e-5, size=224, weights=encoder.WEIGHTS, seed=0):
    names = [p["k"] for p in json.loads((Path(folder) / "parts.json").read_text())]
    leak = sorted(set(names) & set(exclude))
    if leak:
        raise SystemExit(f"evaluation objects in the training folder: {leak[:10]}")
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    d, auto = device.pick(dev, need_gb=6, per_image_mb=30, most=128)
    B = min(batch or auto, len(names))
    data = device.Batches(prefix, d)
    by = [np.flatnonzero(data.y[:, 0] == i) for i in range(len(names))]
    ids = np.array([i for i, b in enumerate(by) if len(b) >= 2])
    m = encoder.build(weights).to(d)
    for p in m.parameters():
        p.requires_grad = False
    train = [p for b in m.blocks[-blocks:] for p in b.parameters()] + list(m.norm.parameters())
    for p in train:
        p.requires_grad = True
    aug = Augment(backgrounds(), d, any_colour=0.3, none=0.0)
    op = torch.optim.AdamW(train, lr=lr, weight_decay=0.05)
    sch = torch.optim.lr_scheduler.OneCycleLR(op, lr, total_steps=steps, pct_start=0.1)
    t, losses = time.time(), []
    for i in range(steps):
        pair = np.array([rng.choice(by[o], 2, replace=False) for o in rng.choice(ids, min(B, len(ids)), replace=False)])
        x, y = data.get(pair.T.reshape(-1))
        n = len(pair)
        with torch.no_grad():
            im = torch.cat([aug(x[:n], y[:n, 1], size)[0], clean(x[n:], size)])
        with torch.amp.autocast(d.type, dtype=torch.bfloat16, enabled=d.type == "cuda"):
            e = m(im)
        l = info_nce(e[:n], e[n:])
        op.zero_grad(set_to_none=True)
        l.backward()
        torch.nn.utils.clip_grad_norm_(train, 1)
        op.step()
        sch.step()
        losses.append(l.item())
        if (i + 1) % 100 == 0 or i + 1 == steps:
            print(f"step {i + 1} of {steps}  loss {np.mean(losses[-100:]):.3f}  {time.time() - t:.0f} s", flush=True)
    torch.save({k: v.cpu() for k, v in m.state_dict().items()}, out)
    if d.type == "cuda":
        print(f"peak GPU memory {torch.cuda.max_memory_allocated() / 2**30:.1f} GB, {B} pairs per step")
    return losses


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("folder"), a.add_argument("prefix"), a.add_argument("out")
    a.add_argument("--device", default="cuda"), a.add_argument("--exclude"), a.add_argument("--steps", type=int, default=4000), a.add_argument("--blocks", type=int, default=4)
    v = a.parse_args()
    finetune(v.folder, v.prefix, v.out, v.device, json.loads(Path(v.exclude).read_text()) if v.exclude else (), v.blocks, v.steps)
