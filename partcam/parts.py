"""Import a folder of meshes: one centred mesh per part, sizes, stable resting poses, warnings.

    python -m partcam.parts <folder with STL/OBJ/3MF/PLY> <out folder> [processes]
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import trimesh

EXT = {".stl", ".obj", ".3mf", ".ply", ".off"}


def one_piece(m: trimesh.Trimesh) -> tuple[trimesh.Trimesh, int]:
    """A file with many loose copies of one piece becomes that one piece. Returns (mesh, number of copies)."""
    c = [p for p in m.split(only_watertight=False) if len(p.faces) >= 4]
    if len(c) < 2:
        return m, 1
    size = np.array([[*sorted(p.extents), p.area] for p in c])
    alike = (np.abs(size - size[0]) <= 0.02 * size.max(0) + 1e-6).all()
    apart = all(not np.all((a.bounds[0] < b.bounds[1]) & (b.bounds[0] < a.bounds[1])) for i, a in enumerate(c[:40]) for b in c[:i])
    return (c[0], len(c)) if alike and apart else (m, 1)


def resting_poses(m: trimesh.Trimesh, most: int = 14) -> list[list[float]]:
    """Convex hull facets whose outline holds the centre of mass: [nx, ny, nz, area], the facet lies on the table."""
    h = m.convex_hull
    com = m.center_mass if m.is_watertight else h.center_mass
    N, A, T = h.face_normals, h.area_faces, h.triangles
    used, out = np.zeros(len(N), bool), []
    for i in np.argsort(-A):
        if used[i]:
            continue
        s = N @ N[i] > 0.9995
        used |= s
        a = A[s].sum()
        if a < 0.004 * A.sum():
            continue
        c = com - N[i] * ((com - T[i][0]) @ N[i])
        b = trimesh.triangles.points_to_barycentric(T[s], np.repeat(c[None], s.sum(), 0))
        if (b > -0.02).all(1).any():
            out.append([*(round(float(x), 5) for x in N[i]), round(float(a), 3)])
    return sorted(out, key=lambda p: -p[3])[:most] or [[0, 0, -1, 1]]


def import_file(f: Path, k: str, out: Path) -> dict | None:
    warn = []
    try:
        m = trimesh.load(f, force="mesh")
        if len(m.faces) < 4 or not np.isfinite(m.vertices).all() or max(m.extents) <= 0:
            raise ValueError("no usable surface")
        m, copies = one_piece(m)
        if copies > 1:
            warn.append(f"{copies} loose copies, one kept")
        if not m.is_watertight:
            warn.append("open mesh")
        if max(m.extents) < 1 or max(m.extents) > 2000:
            warn.append("check units, millimetres expected")
        m.apply_translation(-m.bounds.mean(0))
        box = sorted((float(x) for x in m.bounding_box_oriented.primitive.extents), reverse=True)
        rest = resting_poses(m)
    except Exception as e:
        print(f"skipped {f.name}: {e}")
        return None
    np.savez(out / "mesh" / f"{k}.npz", v=m.vertices.astype("f4"), f=m.faces.astype("i4"))
    return dict(k=k, size=[round(x, 1) for x in box], volume=round(abs(float(m.volume)), 1), faces=len(m.faces), copies=copies, rest=rest, warn=warn)


def import_folder(src, out, jobs: int = 1) -> list[dict]:
    src, out = Path(src), Path(out)
    (out / "mesh").mkdir(parents=True, exist_ok=True)
    files, names = sorted(p for p in src.rglob("*") if p.suffix.lower() in EXT), []
    for f in files:
        k = f.stem
        while k in names:
            k += "_"
        names.append(k)
    if jobs > 1:
        with ProcessPoolExecutor(jobs) as ex:
            parts = list(ex.map(import_file, files, names, [out] * len(files), chunksize=4))
    else:
        parts = [import_file(f, k, out) for f, k in zip(files, names)]
    parts = [p for p in parts if p]
    (out / "parts.json").write_text(json.dumps(parts, indent=0))
    return parts


if __name__ == "__main__":
    P = import_folder(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1)
    print(len(P), "parts;", sum(bool(p["warn"]) for p in P), "with warnings")
