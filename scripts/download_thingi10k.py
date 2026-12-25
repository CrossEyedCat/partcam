"""Download openly licensed Thingi10K models that have nothing to do with ThingiPrint, for fine-tuning.

Only CC BY, CC BY-SA, CC0 and public domain. Left out: all 100 ThingiPrint objects, every model of the same Thingiverse things,
and models with the same surface area or the same face and vertex counts as one of them. Writes models.csv with author and licence.

    python scripts/download_thingi10k.py [--out data/thingi10k] [--models 2000] [--most-gb 1.6]
"""
import argparse
import collections
import csv
import io
import json
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from download_thingiprint import get, intact

R = "2d5d3b2f3cd3711028ad75b12788c13b25559ec6"
HUB = "https://huggingface.co"
FILES = f"{HUB}/datasets/Thingi10K/Thingi10K/resolve/{R}/"
ALLOWED = {"creative commons - attribution", "creative commons - attribution - share alike", "public domain", "public domain dedication", "creative commons - public domain dedication", "cc0"}


def table(name):
    return list(csv.DictReader(io.StringIO(get(FILES + "metadata/" + name)[0].decode("utf-8", "replace")), skipinitialspace=True))


def listing():
    url, out = f"{HUB}/api/datasets/Thingi10K/Thingi10K/tree/{R}/raw_meshes?limit=1000", {}
    while url:
        b, h = get(url)
        out.update({Path(f["path"]).stem: f for f in json.loads(b)})
        link = h.get("Link") or ""
        url = link.split(";")[0].strip("<> ") if 'rel="next"' in link else None
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", default="data/thingi10k"), a.add_argument("--models", type=int, default=2000), a.add_argument("--most-gb", type=float, default=1.6)
    a.add_argument("--per-thing", type=int, default=2), a.add_argument("--seed", type=int, default=20261225)
    v = a.parse_args()
    out = Path(v.out)
    rows, geo, about = table("input_summary.csv"), {g["file_id"]: g for g in table("geometry_data.csv")}, {t["Thing ID"]: t for t in table("contextual_data.csv")}
    print("licences", collections.Counter(r["License"].strip() for r in rows).most_common())
    tp = list(csv.DictReader(open("data/thingiprint/ThingiPrint_CAD/object_metadata.csv", encoding="utf-8-sig")))
    files, things = {r["thingi10k_file_id"] for r in tp}, {r["thingiverse_thing_id"] for r in tp}
    things |= {r["Thing ID"] for r in rows if r["ID"] in files}
    known = [geo[i] for i in files if i in geo]
    print(len(files), "ThingiPrint objects,", len(known), "with geometry data,", len(things), "things")
    counts = {(g["num_faces"], g["num_vertices"]) for g in known}
    area = lambda g: float(g["total_area"]) if g["total_area"] not in ("", "NA") else 0.0
    areas = [area(g) for g in known if area(g)]

    def twin(i):
        g = geo.get(i)
        return g is None or not area(g) or (g["num_faces"], g["num_vertices"]) in counts or any(abs(area(g) - x) <= 1e-4 * x for x in areas)

    hub = listing()
    ok = [r for r in rows if r["License"].strip().lower() in ALLOWED and r["ID"] not in files and r["Thing ID"] not in things and r["ID"] in hub and 20_000 < hub[r["ID"]]["size"] < 5_000_000 and about.get(r["Thing ID"], {}).get("Author", "").strip()]
    n = len(ok)
    ok = [r for r in ok if not twin(r["ID"])]
    print(n, "allowed,", n - len(ok), "dropped as possible copies of ThingiPrint objects")
    random.Random(v.seed).shuffle(ok)
    per, pick, size = collections.Counter(), [], 0
    for r in ok:
        s = hub[r["ID"]]["size"]
        if per[r["Thing ID"]] < v.per_thing and len(pick) < v.models and size + s <= v.most_gb * 1e9:
            per[r["Thing ID"]] += 1
            pick.append(r)
            size += s
    print(len(pick), "models of", len(per), "things,", round(size / 1e9, 2), "GB", flush=True)
    (out / "meshes").mkdir(parents=True, exist_ok=True)

    def fetch(r):
        f = hub[r["ID"]]
        p = out / "meshes" / Path(f["path"]).name
        if not (p.exists() and intact(p.read_bytes(), f)):
            b, _ = get(FILES + f["path"])
            if not intact(b, f):
                raise RuntimeError("hash mismatch " + f["path"])
            p.write_bytes(b)

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(fetch, pick))
    with open(out / "models.csv", "w", newline="", encoding="utf-8") as h:
        w = csv.writer(h)
        w.writerow(["file_id", "thing_id", "title", "author", "license", "source"])
        for r in sorted(pick, key=lambda r: int(r["ID"])):
            t = about[r["Thing ID"]]
            w.writerow([r["ID"], r["Thing ID"], re.sub(r"\s+", " ", t["Name"]).strip(), t["Author"].strip(), r["License"].strip(), f"https://www.thingiverse.com/thing:{r['Thing ID']}"])
    print("all hashes match", flush=True)


if __name__ == "__main__":
    main()
