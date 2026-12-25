"""Pack files, crops, links between parts and the recorded evidence cases."""
import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "-1")
import cv2
import numpy as np
import pytest
import torch
import trimesh

from partcam import crop, evidence, links, pack, parts, train

CASES = json.loads((Path(__file__).parent / "evidence_cases.json").read_text())


@pytest.mark.parametrize("i", range(len(CASES["cases"])))
def test_evidence_cases(i):
    c = CASES["cases"][i]
    E = evidence.Evidence(CASES["parts"], CASES["sure"])
    for s, want in zip(c["steps"], c["expect"]):
        if s[0] == "look":
            E.look([(np.array(z), np.array(e)) for z, e in s[1]], c["camera"])
        elif s[0] == "length":
            E.length = s[1]
        elif s[0] == "reject":
            E.reject()
        else:
            E.confirm(s[1])
        a = E.answer(c["camera"])
        assert (a is None) == (want is None)
        if a:
            assert {k: a[k] for k in ("state", "seen", "top", "second", "views", "ask")} == {k: want[k] for k in ("state", "seen", "top", "second", "views", "ask")}
            assert abs(a["p"] - want["p"]) < 1e-5 and abs(a["gap"] - want["gap"]) < 1e-5


def test_crop_equals_opencv_area():
    a = np.random.default_rng(0).integers(0, 256, (300, 400, 3)).astype(np.uint8)
    got = crop.crop(a, 30, 20, 250, 176)
    want = cv2.resize(a[20:270, 30:280], (176, 176), interpolation=cv2.INTER_AREA)
    assert np.abs(got.astype(int) - want).max() <= 1


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    d = tmp_path_factory.mktemp("models")
    wedge = trimesh.convex.convex_hull(np.array([[0, 0, 0], [30, 0, 0], [0, 20, 0], [0, 0, 10], [12, 0, 10.0]]))
    wedge.export(d / "wedge.stl")
    turned = wedge.copy()
    turned.apply_transform(trimesh.transformations.random_rotation_matrix(np.array([0.2, 0.5, 0.7])))
    turned.export(d / "wedge_copy.stl")
    m = wedge.copy()
    m.vertices[:, 0] *= -1
    m.invert()
    m.export(d / "wedge_mirror.stl")
    trimesh.creation.annulus(4, 8, 16, sections=48).export(d / "spacer_16mm.stl")
    trimesh.creation.annulus(4, 8, 24, sections=48).export(d / "spacer_24mm.stl")
    parts.import_folder(d, d / "set")
    return d


def test_links(folder):
    P = json.loads((folder / "set/parts.json").read_text())
    links.find(folder / "set", P)
    by = {p["k"]: {k: [P[i]["k"] for i in p[k]] for k in ("same", "mirror", "shape")} for p in P}
    assert by["wedge"] == dict(same=["wedge_copy"], mirror=["wedge_mirror"], shape=[])
    assert by["spacer_16mm"] == dict(same=[], mirror=[], shape=["spacer_24mm"])


def test_pack_round_trip(folder, tmp_path):
    P = json.loads((folder / "set/parts.json").read_text())
    torch.manual_seed(0)
    net = train.network(len(P) + 1, pretrained=False).eval()
    torch.save(dict(model=net.state_dict(), parts=[p["k"] for p in P], input=176), tmp_path / "m.pt")
    pack.build(tmp_path / "m.pt", folder / "set", tmp_path / "a.partcam", "Test", drop=["wedge_copy"], jobs=2)
    info, model = pack.read(tmp_path / "a.partcam")
    keep = [i for i, p in enumerate(P) if p["k"] != "wedge_copy"]
    assert [p["name"] for p in info["parts"]] == [P[i]["k"] for i in keep] and info["model"]["none"] == 4
    x = np.random.default_rng(1).integers(0, 256, (2, 176, 176, 3)).astype(np.uint8)
    z, e = pack.Runner(model)(list(x))
    t = (torch.from_numpy(x).permute(0, 3, 1, 2).float() / 255 - torch.tensor(pack.MEAN).view(1, 3, 1, 1)) / torch.tensor(pack.STD).view(1, 3, 1, 1)
    want = net(t).detach().numpy()[:, keep + [len(P)]]
    assert z.shape == (2, 5) and np.abs(z - want).max() < 0.1 * np.ptp(want) + 0.05
    assert np.allclose(np.linalg.norm(e, axis=1), 1, atol=1e-5)


def test_make_command(folder, tmp_path):
    """The whole path on the CPU with three training steps: it must run, not recognise."""
    out = tmp_path / "x.partcam"
    src = tmp_path / "two"
    src.mkdir()
    for n in ("wedge", "spacer_16mm"):
        (src / f"{n}.stl").write_bytes((folder / f"{n}.stl").read_bytes())
    r = subprocess.run([sys.executable, "-m", "partcam", "make", str(src), str(out), "--name", "Two", "--device", "cpu", "--renderer", "soft", "--renders", "16", "--steps", "3"], capture_output=True, text=True, env={**os.environ, "PARTCAM_PRETRAINED": "0"})
    assert r.returncode == 0, r.stderr[-2000:]
    assert pack.read(out)[0]["name"] == "Two"
