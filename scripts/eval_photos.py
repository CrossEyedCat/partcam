"""Accuracy of the shipped set on photos, from the network outputs that the site and the app wrote themselves.

    python scripts/eval_photos.py <part> <photo list.json> <site.json> <app.json> [trained weights.pt]

Groups of photos go through partcam.evidence; tests/evidence_cases.json shows that the site and the app count the same way.
With weights, the PyTorch network looks at the same places of the same photos, without the pack and its smaller numbers.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, ".")
import numpy as np

from partcam import crop, evidence, images, pack, protocol as P

PACK = "web/sample/thingiprint-80.partcam"


def answers(job):
    name, z, e, y, n, parts, sure = job
    out = []
    for g, t in zip(*P.subsets(y, n)):
        E = evidence.Evidence(parts, sure)
        for i in g:
            E.look(list(zip(z[i], e[i])))
        a = E.answer()
        if a is None:
            out.append((-1, False, False, "none", False))
        else:
            five = np.argsort(-E.posterior(), kind="stable")[:5]
            out.append((a["top"], t in E.twins(a["top"]), t in five, a["state"], not a["seen"] and a["p"] > evidence.LIKELY))
    return name, n, out


def torch_looks(weights, names, L, R):
    import torch

    from partcam.train import network

    torch.set_num_threads(8)
    state = torch.load(weights, weights_only=True)
    state = state.get("model", state)
    known = [p["k"] for p in json.load(open("runs/tp/parts.json"))]
    ix = [known.index(k) for k in names] + [len(known)]
    m = network(len(state["fc.bias"]), pretrained=False).eval()
    m.load_state_dict(state)
    body = torch.nn.Sequential(*list(m.children())[:-1], torch.nn.Flatten())
    mean, std = (torch.tensor(v).view(1, 3, 1, 1) for v in (pack.MEAN, pack.STD))
    Z, E = [], []
    with torch.inference_mode():
        for (f, _), r in zip(L, R):
            im = images.load("data/thingiprint/" + f)
            x = torch.from_numpy(np.stack([crop.crop(im, *w) for w in r["windows"]])).permute(0, 3, 1, 2).float() / 255
            e = body((x - mean) / std)
            Z.append(m.fc(e)[:, ix].numpy())
            E.append(torch.nn.functional.normalize(e, dim=1).numpy())
    return np.array(Z), np.array(E)


if __name__ == "__main__":
    part, L = sys.argv[1], json.load(open(sys.argv[2]))
    info, _ = pack.read(PACK)
    parts, sure, y = info["parts"], info["sure"], np.array([t for _, t in L])
    raw = {"site": json.load(open(sys.argv[3])), "app": json.load(open(sys.argv[4]))}
    S = {k: (np.array([r["z"] for r in v]), np.array([r["e"] for r in v])) for k, v in raw.items()}
    if len(sys.argv) > 5:
        S["pytorch"] = torch_looks(sys.argv[5], [p["name"] for p in parts], L, raw["site"])
    jobs = [(k, z, e, y, n, parts, sure) for k, (z, e) in S.items() for n in P.VIEWS if (np.bincount(y) >= n).any()]
    with ProcessPoolExecutor(8) as ex:
        A = {(k, n): v for k, n, v in ex.map(answers, jobs)}
    out = dict(part=part, photos=len(y), objects=len(set(y.tolist())), sure=sure, rows=[], ms={k: [float(np.percentile([r["ms"] for r in v], q)) for q in (50, 90)] for k, v in raw.items()})
    pc = lambda v: "{:.1f} [{:.1f}, {:.1f}]".format(*(100 * x for x in v))
    for (k, n), a in A.items():
        t, one = P.subsets(y, n)[1], np.ones(len(a))
        ok, five, st = np.array([x[1] for x in a]), np.array([x[2] for x in a]), np.array([x[3] for x in a])
        s, l, lost = st == "sure", st == "likely", np.array([x[4] for x in a])
        row = dict(by=k, photos=n, objects=len(set(t.tolist())), groups=len(t), top1=P.bootstrap(ok, one, t), top5=P.bootstrap(five, one, t), sure_right=P.bootstrap(ok & s, s, t), sure_share=P.bootstrap(s, one, t),
                   sure_groups=int(s.sum()), sure_wrong=int((s & ~ok).sum()), sure_wrong_objects=len(set(t[s & ~ok].tolist())), none=int((st == "none").sum()),
                   likely_right=P.bootstrap(ok & l, l, t), likely_share=P.bootstrap(l, one, t), refused=int(lost.sum()), refused_right=int((lost & ok).sum()))
        out["rows"].append(row)
        print(f"{part} {k:8s} {n} photo(s), {row['objects']} objects, {len(t)} groups: top-1 {pc(row['top1'])}  top-5 {pc(row['top5'])}  sure: right {pc(row['sure_right'])}, share {pc(row['sure_share'])}, wrong {row['sure_wrong']} of {row['sure_groups']} ({row['sure_wrong_objects']} objects), none {row['none']}; likely: right {pc(row['likely_right'])}, share {pc(row['likely_share'])}; held back by the empty-scene limit {row['refused']}, of these right {row['refused_right']}")
    out["same_answer"] = {f"{a} = {b}": float(np.mean([p[0] == q[0] for p, q in zip(A[a, 1], A[b, 1])])) for a, b in (("site", "app"), ("site", "pytorch"), ("app", "pytorch")) if (b, 1) in A}
    print("same answer for one photo:", out["same_answer"], " ms per photo, median and 90 %:", out["ms"])
    json.dump(out, open(f"runs/result_shipped_{part}.json", "w"), indent=1)
