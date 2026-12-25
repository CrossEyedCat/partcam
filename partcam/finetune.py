"""One-time contrastive fine-tuning of DINOv2 ViT-S/14 on unrelated models, so that new parts need no training.

Two different renders of one object are a positive pair: one photo-like (random background, light, blur, fingers), one clean like
the library. All other objects in the batch are negatives. Evaluation objects must not be in the training folder; `--exclude`
takes a JSON list of names and the run stops if one of them is found.

Some objects are held out (`--held 150`): every 500 steps photo-like renders of them are matched against clean ones, with all
training objects in the library as well. The run saves a checkpoint and stops when another program needs the GPU.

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


def finetune(folder, prefix, out, dev="cuda", exclude=(), blocks=4, steps=4000, batch=None, lr=2e-5, size=224, weights=encoder.WEIGHTS, seed=0, held=0):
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
    out_ids = np.sort(np.random.default_rng(1).choice(ids, held, replace=False)) if held else ids[:0]
    ids = np.setdiff1d(ids, out_ids)
    m = encoder.build(weights).to(d)
    for p in m.parameters():
        p.requires_grad = False
    train = [p for b in m.blocks[-blocks:] for p in b.parameters()] + list(m.norm.parameters())
    for p in train:
        p.requires_grad = True
    aug = Augment(backgrounds(), d, any_colour=0.3, none=0.0)
    op = torch.optim.AdamW(train, lr=lr, weight_decay=0.05)
    sch = torch.optim.lr_scheduler.OneCycleLR(op, lr, total_steps=steps, pct_start=0.1)
    t, losses, start, ck = time.time(), [], 0, Path(f"{out}.ckpt")

    @torch.no_grad()
    def check():
        """Top-1 of held-out objects: one photo-like render against the mean of the clean ones of all objects."""
        m.eval()
        with torch.random.fork_rng(devices=[d] if d.type == "cuda" else []), torch.amp.autocast(d.type, dtype=torch.bfloat16, enabled=d.type == "cuda"):
            torch.manual_seed(1)
            lib = []
            for o in np.concatenate([out_ids, ids]):
                lib.append(by[o][4:12] if o in held_set else by[o][:8])
            c = []
            flat = np.concatenate(lib)
            for j in range(0, len(flat), 256):
                c.append(F.normalize(m(clean(data.get(flat[j : j + 256])[0], size)).float(), dim=1))
            c, own = torch.cat(c), torch.tensor(np.repeat(np.arange(len(lib)), [len(b) for b in lib]), device=d)
            c = F.normalize(torch.zeros(len(lib), c.shape[1], device=d).index_add_(0, own, c), dim=1)
            hit = n = 0
            for j in range(0, len(out_ids), 64):
                q = np.concatenate([by[o][:4] for o in out_ids[j : j + 64]])
                x, y = data.get(q)
                e = F.normalize(m(aug(x, y[:, 1], size)[0]).float(), dim=1)
                truth = torch.arange(j, j + len(q) // 4, device=d).repeat_interleave(4)
                hit, n = hit + ((e @ c.T).argmax(1) == truth).sum().item(), n + len(q)
        return hit / n

    held_set = set(out_ids.tolist())
    if ck.exists():
        c = torch.load(ck, weights_only=True)
        if c["steps"] == steps and c["batch"] == B:
            m.load_state_dict(c["model"]), op.load_state_dict(c["op"]), sch.load_state_dict(c["sch"])
            start = c["i"]
            print("resumed at step", start, flush=True)
    save = lambda i: torch.save(dict(model=m.state_dict(), op=op.state_dict(), sch=sch.state_dict(), i=i, steps=steps, batch=B), ck)
    if held:
        print(f"held-out renders, {len(out_ids)} objects among {len(names)}: top-1 {check():.3f} at step {start}", flush=True)
    for i in range(start, steps):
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
            if d.type == "cuda" and device.others_need_gpu():
                save(i + 1)
                raise SystemExit(f"another program needs the GPU: saved at step {i + 1}, run the same command to go on")
        if (i + 1) % 500 == 0:
            save(i + 1)
            if held:
                print(f"  held-out renders: top-1 {check():.3f}", flush=True)
    ck.unlink(missing_ok=True)
    torch.save({k: v.cpu() for k, v in m.state_dict().items()}, out)
    if d.type == "cuda":
        print(f"peak GPU memory {torch.cuda.max_memory_allocated() / 2**30:.1f} GB, {B} pairs per step")
    return losses


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("folder"), a.add_argument("prefix"), a.add_argument("out")
    a.add_argument("--device", default="cuda"), a.add_argument("--exclude"), a.add_argument("--steps", type=int, default=4000), a.add_argument("--blocks", type=int, default=4), a.add_argument("--held", type=int, default=0), a.add_argument("--lr", type=float, default=2e-5)
    v = a.parse_args()
    finetune(v.folder, v.prefix, v.out, v.device, json.loads(Path(v.exclude).read_text()) if v.exclude else (), v.blocks, v.steps, lr=v.lr, held=v.held)
