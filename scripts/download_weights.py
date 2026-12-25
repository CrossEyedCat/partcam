"""Fetch the pinned DINOv2 ViT-S/14 weights (Apache 2.0) and check them."""
import hashlib
import sys
from pathlib import Path

sys.path[:0] = [".", "scripts"]
from download_thingiprint import get

from partcam.encoder import SHA256, SOURCE, WEIGHTS

p = Path(WEIGHTS)
if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != SHA256:
    b, _ = get(SOURCE)
    if hashlib.sha256(b).hexdigest() != SHA256:
        raise SystemExit("hash mismatch")
    p.parent.mkdir(exist_ok=True)
    p.write_bytes(b)
print("ok", p)
