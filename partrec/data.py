"""Photo and render lists of an evaluation set laid out like ThingiPrint."""
import json
from pathlib import Path

from .protocol import split

ROOT = Path("data/thingiprint")


def objects(root=ROOT):
    return json.loads((Path(root) / "allowed_objects.json").read_text())


def listing(folder: Path, objs):
    return {o: sorted(p.name for p in (folder / o).iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")) for o in objs if (folder / o).is_dir()}


def items(part: str, root=ROOT):
    """part: render | dev | test | aux -> (paths, object index per path)."""
    root, objs = Path(root), objects(root)
    folder = root / {"render": "ThingiPrint_Renders", "aux": "ThingiPrint_Auxiliary"}.get(part, "ThingiPrint") / "test"
    files = listing(folder, objs)
    if part in ("dev", "test"):
        files = split(files)[part == "test"]
    ix = {o: i for i, o in enumerate(objs)}
    out = [(folder / o / f, ix[o]) for o in sorted(files) for f in files[o]]
    return [p for p, _ in out], [i for _, i in out]
