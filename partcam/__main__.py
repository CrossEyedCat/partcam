"""One command from a folder of models to a pack for the site and the app.

    python -m partcam make <folder with STL, OBJ, 3MF or PLY> <out.partcam> --name "Desk lamp arm"

Steps: import, render, train, pack. Training needs an NVIDIA card (87 parts took 2.3 GB of its memory); `--device cpu --renderer soft --steps 20` only checks the path.
Work files go to <out>.work and are reused when the command runs again.
"""
import argparse
import os
from pathlib import Path


def make(v):
    from . import pack, parts, render, train

    out, work = Path(v.out), Path(v.work or f"{v.out}.work")
    work.mkdir(parents=True, exist_ok=True)
    if not (work / "parts.json").exists():
        P = parts.import_folder(v.folder, work)
    else:
        import json

        P = json.loads((work / "parts.json").read_text())
    if len(P) < 2:
        raise SystemExit("at least two usable models are needed")
    for p in P:
        for w in p["warn"]:
            print(f"  {p['k']}: {w}")
    n = v.renders or train.default_renders(len(P))
    print(f"{len(P)} parts, {n} renders", flush=True)
    if not (work / "renders_y.npy").exists():
        render.render(work, n, 1, work / "renders", v.renderer)
    if not (work / "model.pt").exists():
        train.train(work, work / "renders", work / "model.pt", v.device, v.colours.split(","), v.steps, pretrained=os.environ.get("PARTCAM_PRETRAINED", "1") != "0")
    pack.build(work / "model.pt", work, out, v.name or Path(v.folder).name, v.about)
    print(f"{out}: {out.stat().st_size / 1e6:.1f} MB. Open it on the site or in the app under Sets.")


if __name__ == "__main__":
    a = argparse.ArgumentParser(prog="partcam", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    m = a.add_subparsers(dest="cmd", required=True).add_parser("make", help="folder of models -> .partcam")
    m.add_argument("folder"), m.add_argument("out"), m.add_argument("--name"), m.add_argument("--about", help="CSV: name, title, author, license, license_url, source")
    m.add_argument("--colours", default="#f2f2f2", help="filament colours, comma separated"), m.add_argument("--device", default="cuda"), m.add_argument("--renderer", default="gl", choices=["gl", "soft"])
    m.add_argument("--steps", type=int), m.add_argument("--renders", type=int), m.add_argument("--work")
    make(a.parse_args())
