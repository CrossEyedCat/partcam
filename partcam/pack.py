"""Write and read .partcam files: one zip with the network, the part list and the pictures. Format: docs/PACK.md

    python -m partcam.pack <model.pt> <parts folder> <out.partcam> --name "Desk lamp arm" [--about parts.csv] [--drop names.json]
"""
import argparse
import csv
import io
import json
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from . import crop, evidence, links, thumbs

FORMAT = 1
MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
# measured on development photos of the sample set, see docs/RESULTS.md; other sets start with the same numbers
SURE = {"1": 5.5, "2": 5.5, "3": 5.0, "none": 0.02}
ABOUT = ("title", "author", "license", "license_url", "source")


def to_onnx(state, keep, size) -> bytes:
    """logits (parts, then "nothing in frame") and the unit-length 512 numbers before the last layer."""
    import torch

    from .train import network

    classes = len(state["fc.bias"])
    m = network(classes, pretrained=False)
    m.load_state_dict(state)
    ix = list(keep) + [classes - 1]

    class Net(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.body = torch.nn.Sequential(*list(m.children())[:-1], torch.nn.Flatten())
            self.fc = torch.nn.Linear(512, len(ix))
            self.fc.weight.data, self.fc.bias.data = m.fc.weight.data[ix], m.fc.bias.data[ix]

        def forward(self, x):
            e = self.body(x)
            return self.fc(e), e / e.pow(2).sum(1, keepdim=True).sqrt()

    b = io.BytesIO()
    n = Net().eval()
    torch.onnx.export(n, (torch.zeros(1, 3, size, size),), b, input_names=["image"], output_names=["logits", "embedding"], dynamic_axes={k: {0: "n"} for k in ("image", "logits", "embedding")}, opset_version=17, dynamo=False)
    return b.getvalue()


def shrink(model: bytes, kind: str) -> bytes:
    """Store big weights as int8 (one scale per output channel) or fp16. The arithmetic stays fp32: the runtime unpacks them on loading."""
    import onnx
    from onnx import helper, numpy_helper

    if kind == "fp32":
        return model
    m = onnx.load_from_string(model)
    new, first = [], []
    axis = {n.input[1]: (1 if n.op_type == "Gemm" and not any(a.name == "transB" and a.i for a in n.attribute) else 0) for n in m.graph.node if n.op_type in ("Conv", "Gemm")}
    axis |= {n.input[1]: 1 for n in m.graph.node if n.op_type == "MatMul"}
    for t in m.graph.initializer:
        w = numpy_helper.to_array(t)
        if w.dtype != np.float32 or w.ndim < 2 or w.size < 1000 or t.name not in axis:
            new.append(t)
            continue
        if kind == "fp16":
            new.append(numpy_helper.from_array(w.astype(np.float16), t.name + "_h"))
            first.append(helper.make_node("Cast", [t.name + "_h"], [t.name], to=onnx.TensorProto.FLOAT))
            continue
        other = tuple(i for i in range(w.ndim) if i != axis[t.name])
        s = np.abs(w).max(other, keepdims=True) / 127 + 1e-12
        new.append(numpy_helper.from_array(np.round(w / s).astype(np.int8), t.name + "_q"))
        new.append(numpy_helper.from_array(s.astype(np.float32), t.name + "_s"))
        first += [helper.make_node("Cast", [t.name + "_q"], [t.name + "_f"], to=onnx.TensorProto.FLOAT), helper.make_node("Mul", [t.name + "_f", t.name + "_s"], [t.name])]
    del m.graph.initializer[:]
    m.graph.initializer.extend(new)
    nodes = first + list(m.graph.node)
    del m.graph.node[:]
    m.graph.node.extend(nodes)
    onnx.checker.check_model(m)
    return m.SerializeToString()


class Runner:
    """The network of a pack on the CPU."""

    def __init__(self, model: bytes, threads=4):
        import onnxruntime as ort

        o = ort.SessionOptions()
        o.intra_op_num_threads = threads
        self.s = ort.InferenceSession(model, o, providers=["CPUExecutionProvider"])

    def __call__(self, crops):
        x = (np.stack(crops).astype(np.float32) / 255 - np.float32(MEAN)) / np.float32(STD)
        return self.s.run(None, {"image": x.transpose(0, 3, 1, 2)})

    def look(self, rgb, windows=None):
        h, w = rgb.shape[:2]
        z, e = self([crop.crop(rgb, *q) for q in windows or crop.zooms(w, h)])
        return list(zip(z, e))


def write(out, model: bytes, parts: list[dict], pictures: list[bytes], name: str, size=176, sure=SURE, note=""):
    info = dict(format=FORMAT, name=name, note=note, model=dict(file="model.onnx", input=size, mean=MEAN, std=STD, none=len(parts)), sure=sure, parts=parts)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        def add(n, b):
            z.writestr(zipfile.ZipInfo(n, (2025, 1, 1, 0, 0, 0)), b, zipfile.ZIP_DEFLATED)  # fixed date: same input, same file
        add("pack.json", json.dumps(info, ensure_ascii=False, separators=(",", ":")).encode())
        add("model.onnx", model)
        for p, b in zip(parts, pictures):
            add(p["picture"], b)


def read(path):
    with zipfile.ZipFile(path) as z:
        info = json.loads(z.read("pack.json"))
        if info["format"] != FORMAT:
            raise ValueError(f"pack format {info['format']}, this version reads {FORMAT}")
        return info, z.read(info["model"]["file"])


def build(weights, folder, out, name, about=None, drop=(), kind="int8", sure=SURE, note="", jobs=4):
    import torch

    z = torch.load(weights, weights_only=True)
    known = {p["k"]: p for p in json.loads((Path(folder) / "parts.json").read_text())}
    keep = [i for i, k in enumerate(z["parts"]) if k not in set(drop)]
    parts = links.find(folder, [known[z["parts"][i]] for i in keep])
    rows = {}
    if about:
        for r in csv.DictReader(open(about, encoding="utf-8-sig")):
            rows[r.get("file_id") or r.get("thingi10k_file_id") or r["name"]] = r
    with ProcessPoolExecutor(jobs) as ex:
        drawn = list(ex.map(thumbs.picture, [str(folder)] * len(parts), parts))
    pictures, entries = [b for b, _ in drawn], []
    for i, (p, (_, mm)) in enumerate(zip(parts, drawn)):
        r = rows.get(p["k"], {})
        who = dict(title=r.get("title", ""), author=r.get("author") or r.get("creator", ""), license=r.get("license", ""), license_url=r.get("license_url", ""), source=r.get("source") or r.get("thingiverse_url", ""))
        entries.append(dict(name=p["k"], size=p["size"], copies=p["copies"], same=p["same"], mirror=p["mirror"], shape=p["shape"], check=p["warn"], picture=f"pictures/{i:04d}.webp", picture_mm=mm, **({"about": who} if any(who.values()) else {})))
    model = shrink(to_onnx(z["model"], keep, z["input"]), kind)
    write(out, model, entries, pictures, name, z["input"], sure, note)
    return entries


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("weights"), a.add_argument("folder"), a.add_argument("out"), a.add_argument("--name", default="My parts"), a.add_argument("--note", default="")
    a.add_argument("--about", help="CSV with name (or file_id), title, author, license, license_url, source"), a.add_argument("--drop", help="JSON list of parts to leave out")
    a.add_argument("--weights-as", default="int8", choices=["int8", "fp16", "fp32"]), a.add_argument("--sure", help="JSON file with the thresholds")
    v = a.parse_args()
    E = build(v.weights, v.folder, v.out, v.name, v.about, json.loads(Path(v.drop).read_text()) if v.drop else (), v.weights_as, json.loads(Path(v.sure).read_text()) if v.sure else SURE, v.note)
    print(f"{v.out}: {len(E)} parts, {Path(v.out).stat().st_size / 1e6:.1f} MB")
