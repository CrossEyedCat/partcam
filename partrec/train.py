"""Train a ResNet18 classifier (all parts + "nothing in frame") on layered renders.

    python -m partrec.train <parts folder> <render prefix> <out.pt> [--device cuda|cpu] [--colours "#f2f2f2,#202020"] [--steps N]
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from . import device
from .augment import Augment, backgrounds


def network(classes, pretrained=True):
    import torchvision

    m = torchvision.models.resnet18(weights="IMAGENET1K_V1" if pretrained else None)
    m.fc = nn.Linear(512, classes)
    return m


def default_steps(parts: int) -> int:
    """The reference run (125 parts) took about 63 steps of 256 images per part."""
    return int(np.clip(63 * parts, 2500, 16000))


def default_renders(parts: int) -> int:
    return int(np.clip(768 * parts, 20000, 150000))


def train(folder, prefix, out, dev="cuda", colours=("#f2f2f2",), steps=None, batch=None, pretrained=True, seed=0):
    parts = json.loads((Path(folder) / "parts.json").read_text())
    torch.manual_seed(seed)
    d, auto = device.pick(dev, need_gb=5, per_image_mb=17)
    B = batch or auto
    steps = steps or round(default_steps(len(parts)) * 256 / B)
    data, aug, rng = device.Batches(prefix, d), Augment(backgrounds(), d, colours), np.random.default_rng(seed)
    if len(data) < B:
        raise SystemExit("fewer renders than one batch")
    m = network(len(parts) + 1, pretrained).to(d, memory_format=torch.channels_last).train()
    lr = 1e-3 * (B / 256) ** 0.5
    op = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=0.03)
    sch = torch.optim.lr_scheduler.OneCycleLR(op, lr, total_steps=steps, pct_start=0.15)
    t, i, hit, tot, losses = time.time(), 0, 0, 0, []
    while i < steps:
        for x, y in data.epoch(B, rng):
            with torch.no_grad():
                im, none = aug(x, y[:, 1])
            y = torch.where(none, len(parts), y[:, 0])
            with torch.amp.autocast(d.type, dtype=torch.bfloat16, enabled=d.type == "cuda"):  # float16 was about five times slower in the reference run
                z = m(im.contiguous(memory_format=torch.channels_last))
                l = F.cross_entropy(z.float(), y, label_smoothing=0.03)
            op.zero_grad(set_to_none=True)
            l.backward()
            nn.utils.clip_grad_norm_(m.parameters(), 5)
            op.step()
            sch.step()
            hit, tot, i = hit + (z.argmax(1) == y).sum().item(), tot + len(y), i + 1
            losses.append(l.item())
            if i % 200 == 0 or i == steps:
                print(f"step {i} of {steps}  loss {np.mean(losses[-200:]):.3f}  acc {hit / tot:.3f}  {time.time() - t:.0f} s", flush=True)
                hit = tot = 0
            if i >= steps:
                break
    torch.save(dict(model={k: v.cpu() for k, v in m.state_dict().items()}, parts=[p["k"] for p in parts], input=data.x.shape[1]), out)
    if d.type == "cuda":
        print(f"peak GPU memory {torch.cuda.max_memory_allocated() / 2**30:.1f} GB, batch {B}")
    return losses


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("folder"), a.add_argument("prefix"), a.add_argument("out")
    a.add_argument("--device", default="cuda"), a.add_argument("--colours", default="#f2f2f2"), a.add_argument("--steps", type=int)
    v = a.parse_args()
    train(v.folder, v.prefix, v.out, v.device, v.colours.split(","), v.steps)
