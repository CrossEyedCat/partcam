"""Download the openly licensed part of ThingiPrint at a pinned revision and verify every file.

The licence table comes first. Objects whose mesh licence is non-commercial (NC) or unknown are never
downloaded: not the mesh, not the renders, not the photos.

    python scripts/download_thingiprint.py [--out data/thingiprint]
"""
import argparse
import collections
import csv
import hashlib
import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = "fanismathioulakis/thingiprint"
REVISION = "233206aa583353b2b8b9175f0e5200942bbc0ff5"
BASE = f"https://huggingface.co/datasets/{REPO}/resolve/{REVISION}/"
TREE = f"https://huggingface.co/api/datasets/{REPO}/tree/{REVISION}?recursive=true&limit=1000"
UA = {"User-Agent": "part-recognizer-dataset-script"}


def get(url, tries=6):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read(), r.headers
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 ** i)


def tree():
    url, out = TREE, []
    while url:
        body, head = get(url)
        out += json.loads(body)
        link = head.get("Link") or ""
        url = link.split(";")[0].strip("<> ") if 'rel="next"' in link else None
    return {f["path"]: f for f in out if f["type"] == "file"}


def intact(data: bytes, f: dict) -> bool:
    """Compare with the hash the hub stores: sha256 for LFS files, git blob sha1 for the others."""
    if f.get("lfs"):
        return hashlib.sha256(data).hexdigest() == f["lfs"]["oid"]
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() == f["oid"]


def licence_class(text: str) -> str:
    """Return 'nc', 'open' or 'unknown'. Anything not recognised is treated as not allowed."""
    t = text.lower().replace("_", "-")
    if "non-commercial" in t or "noncommercial" in t or "-nc" in t or " nc" in t:
        return "nc"
    if "no derivatives" in t or "noderiv" in t or "-nd" in t:
        return "unknown"
    if any(k in t for k in ("attribution", "cc by", "cc-by", "gpl", "gnu", "bsd", "public domain", "cc0")):
        return "open"
    return "unknown"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/thingiprint")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    out = Path(a.out)
    files = tree()

    def fetch(path):
        p, f = out / path, files[path]
        if p.exists() and intact(p.read_bytes(), f):
            return 0
        data, _ = get(BASE + urllib.parse.quote(path))
        if not intact(data, f):
            raise RuntimeError(f"hash mismatch: {path}")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return len(data)

    for p in [p for p in files if p.startswith("ThingiPrint_CAD/") and "/meshes/" not in p] + ["README.md"]:
        fetch(p)
    rows = list(csv.DictReader(open(out / "ThingiPrint_CAD/object_metadata.csv", encoding="utf-8-sig")))
    print("columns:", list(rows[0]))
    id_col = next(c for c in rows[0] if "file" in c.lower() and "id" in c.lower())
    lic_col = next(c for c in rows[0] if "license" in c.lower() and "url" not in c.lower())
    print("licences:", dict(collections.Counter(r[lic_col] for r in rows)))
    ok = {r[id_col] for r in rows if licence_class(r[lic_col]) == "open"}
    print("objects kept", len(ok), "of", len(rows))

    def obj(path):
        s = path.split("/")
        if path.startswith("ThingiPrint_CAD/meshes/"):
            return Path(s[-1]).stem
        return s[2] if len(s) == 4 and s[1] == "test" else None

    want = [p for p in files if obj(p) in ok]
    print("files", len(want), "MB", round(sum(files[p]["size"] for p in want) / 1e6, 1), flush=True)
    with ThreadPoolExecutor(a.jobs) as ex:
        got = sum(ex.map(fetch, want))
    sums = {}
    for line in open(out / "ThingiPrint_CAD/SHA256SUMS", encoding="utf-8"):
        if line.strip():
            h, name = line.split(maxsplit=1)
            sums[Path(name.strip().lstrip("*")).name] = h.lower()
    bad = [i for i in ok if hashlib.sha256((out / f"ThingiPrint_CAD/meshes/{i}.stl").read_bytes()).hexdigest() != sums.get(i + ".stl")]
    if bad:
        raise SystemExit(f"SHA256SUMS mismatch: {bad}")
    (out / "allowed_objects.json").write_text(json.dumps(sorted(ok), indent=0))
    (out / "REVISION").write_text(REVISION + "\n")
    print(f"downloaded {got / 1e6:.1f} MB; {len(want)} files match the hub hashes; {len(ok)} meshes match SHA256SUMS")


if __name__ == "__main__":
    main()
