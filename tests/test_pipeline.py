"""The training path end to end on three tiny shapes, CPU only."""
import json
import os

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "-1")
import numpy as np
import pytest
import torch
import trimesh

from partrec import finetune, parts, render, train


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    d = tmp_path_factory.mktemp("parts")
    trimesh.creation.box((30, 20, 10)).export(d / "box.stl")
    trimesh.creation.cylinder(5, 40, sections=24).export(d / "rod.stl")
    pins = [trimesh.creation.cylinder(2, 8, sections=12) for _ in range(6)]
    for i, p in enumerate(pins):
        p.apply_translation([i * 10, 0, 0])
    trimesh.util.concatenate(pins).export(d / "pins.stl")
    (d / "broken.stl").write_bytes(b"not a mesh")
    out = d / "set"
    parts.import_folder(d, out)
    render.render(out, 24, 1, d / "r", lambda p: render.Soft(p, points=40_000, shadow=64))
    return d


def test_import(folder):
    P = {p["k"]: p for p in json.loads((folder / "set/parts.json").read_text())}
    assert set(P) == {"box", "rod", "pins"}
    assert P["box"]["size"] == [30, 20, 10] and len(P["box"]["rest"]) == 6
    assert P["pins"]["copies"] == 6 and P["pins"]["size"][0] == 8


def test_renders_show_a_lit_part(folder):
    x, y = np.load(folder / "r_x.npy"), np.load(folder / "r_y.npy")
    m = x[..., 3] > 0
    cover = m.mean((1, 2))
    assert (cover > 0.05).all() and (cover < 0.95).all()
    assert all(x[i, ..., 1][m[i]].mean() > 10 for i in range(len(x)))
    assert set(y[:, 0]) == {0, 1, 2} and 0 < y[:, 1].mean() < 1


def test_part_is_centred_and_not_mirrored():
    """A point to the right of and above the centre must land right and up in the picture."""
    m = trimesh.creation.box((2, 2, 2))
    p = render.Part.__new__(render.Part)
    p.v, p.f, p.rest, p.radius = m.vertices.astype("f4"), m.faces, np.array([[0, 0, -1, 1.0]]), 3**0.5
    sc = render.scene(p, np.random.default_rng(0), table=False)
    B = render.basis(np.array([0, 0, 1.0]))
    c = lambda w: (lambda q: q[:2] / q[3])(sc["M"] @ np.append(w, 1))
    assert (c(B[0] * 0.2 + B[1] * 0.2) > c(np.zeros(3))).all()


def test_training_learns(folder):
    torch.set_num_threads(4)
    l = train.train(folder / "set", folder / "r", folder / "m.pt", "cpu", steps=30, batch=16, pretrained=False)
    assert np.mean(l[-5:]) < np.mean(l[:5])


def test_finetune_runs_and_guards_against_leaks(folder):
    if not os.path.exists(finetune.encoder.WEIGHTS):
        pytest.skip("weights not downloaded")
    l = finetune.finetune(folder / "set", folder / "r", folder / "f.pt", "cpu", steps=3, blocks=1)
    assert np.isfinite(l).all()
    with pytest.raises(SystemExit):
        finetune.finetune(folder / "set", folder / "r", folder / "f.pt", "cpu", exclude=["box"], steps=1)
