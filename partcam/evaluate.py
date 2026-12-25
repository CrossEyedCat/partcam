"""Shared evaluation for every method. A method is a set of named score matrices (photos x objects) per split.

    python -m partcam.evaluate choose retrieval      pick settings on the development split -> runs/choice_retrieval.json
    python -m partcam.evaluate test retrieval        score test and second-printer photos once -> runs/result_retrieval.json
"""
import json
import sys
from pathlib import Path

import numpy as np

from . import protocol as P

EMB, RUNS = Path("runs/emb"), Path("runs")


def embedding(part, how, size, desc, tag=""):
    z = np.load(EMB / f"{part}_{how}_{size}{tag}.npz")
    return z[desc], z["y"]


def retrieval_scores(q, lib, lib_y, rule):
    """Cosine similarity to the best single view or to the mean vector of each object."""
    n = lib_y.max() + 1
    if rule == "mean":
        c = np.stack([lib[lib_y == i].mean(0) for i in range(n)])
        return q @ (c / np.linalg.norm(c, axis=1, keepdims=True)).T
    s = q @ lib.T
    return np.stack([s[:, lib_y == i].max(1) for i in range(n)], 1)


# simplest first: ties go to the earlier entry (smaller input, simpler descriptor)
SETTINGS = [(size, desc) for size in (224, 336) for desc in ("cls", "cls+mean")]
FILLS = {"asis": ["asis"], "cut": ["grey", "black"]}


class Retrieval:
    def __init__(self, tag="", lib="render"):
        self.tag, self.lib = tag, lib

    def families(self):
        return {f"{rule}|{inp}": [dict(rule=rule, how=h, size=s, desc=d) for s, d in SETTINGS for h in FILLS[inp]] for inp in ("asis", "cut") for rule in ("mean", "best")}

    def scores(self, part, c):
        lib, ly = embedding(self.lib, c["how"], c["size"], c["desc"], self.tag)
        q, y = embedding(part, c["how"], c["size"], c["desc"], self.tag)
        return retrieval_scores(q, lib, ly, c["rule"]), y


class Trained:
    """Log-probabilities written by partcam.classify: runs/scores/<tag>_<part>_<how>.npz"""

    def __init__(self, tag):
        self.tag = tag

    def families(self):
        return {"asis": [dict(how="asis")], "zoom": [dict(how="zoom")], "cut": [dict(how="grey"), dict(how="black")]}

    def scores(self, part, c):
        z = np.load(RUNS / f"scores/{self.tag}_{part}_{c['how']}.npz")
        return z["s"], z["y"]


def method(name):
    if name == "retrieval":
        return Retrieval()
    if name == "retrieval_own":
        return Retrieval(lib="own")
    kind, tag = name.split(":", 1)  # retrieval:<tag> and retrieval_own:<tag> for fine-tuned encoders, trained:<tag> for classifiers
    return Trained(tag) if kind == "trained" else Retrieval("_" + tag, "own" if kind == "retrieval_own" else "render")


def thresholds(s, y):
    out = {}
    for n in (1, 2, 3):
        g, t = P.subsets(y, n)
        z = P.group_scores(s, g)
        ok, best = P.rank_of_truth(z, t) == 0, None
        for k, v in P.signals(z).items():
            th, cov = P.pick_threshold(v, ok)
            if best is None or cov > best["coverage"]:
                best = dict(signal=k, threshold=th, coverage=cov)
        out[n] = best
    return out


def choose(name):
    m, out = method(name), {}
    for fam, cfgs in m.families().items():
        rows = []
        for c in cfgs:
            s, y = m.scores("dev", c)
            r = P.rank_of_truth(s, y)
            rows.append(dict(config=c, top1=float((r == 0).mean()), top5=float((r < 5).mean()), n=len(y)))
        b = max(rows, key=lambda x: x["top1"])  # max keeps the first of equal entries
        out[fam] = dict(**b, thresholds=thresholds(*m.scores("dev", b["config"])), tried=rows)
    primary = max(out, key=lambda k: out[k]["top1"])
    (RUNS / f"choice_{name.replace(':', '_')}.json").write_text(json.dumps(dict(primary=primary, families=out), indent=1))
    for f, v in out.items():
        print(f"{'*' if f == primary else ' '} {f:10s}", {k: v[k] for k in ("config", "top1", "top5", "n")})
        for r in v["tried"]:
            print("      ", r["config"], f"{r['top1']:.3f} {r['top5']:.3f}")
        print("       thresholds", v["thresholds"])


def measure(s, y, th):
    rows = []
    for n in P.VIEWS:
        if (np.bincount(y) >= n).sum() == 0:
            continue
        g, t = P.subsets(y, n)
        z = P.group_scores(s, g)
        r, one = P.rank_of_truth(z, t), np.ones(len(t))
        # objects count by their number of photos for n = 1 and equally for n > 1
        c = th[str(min(n, 3))]
        yes = P.signals(z)[c["signal"]] >= c["threshold"]
        rows.append(dict(photos=n, objects=len(np.unique(t)), queries=len(t), top1=P.bootstrap(r == 0, one, t), top5=P.bootstrap(r < 5, one, t),
                         precision=P.bootstrap((r == 0) & yes, yes, t), coverage=P.bootstrap(yes, one, t), accepted=int(yes.sum()), signal=c["signal"], threshold=c["threshold"]))
    return rows


def test(name):
    ch, m, out = json.loads((RUNS / f"choice_{name.replace(':', '_')}.json").read_text()), method(name), {}
    for fam, v in ch["families"].items():
        out[fam] = {part: measure(*m.scores(part, v["config"]), v["thresholds"]) for part in ("test", "aux")}
    (RUNS / f"result_{name.replace(':', '_')}.json").write_text(json.dumps(dict(primary=ch["primary"], results=out), indent=1))
    p = lambda x: "{:.1f} [{:.1f}, {:.1f}]".format(*(100 * a for a in x))
    for fam, parts in out.items():
        for part, rows in parts.items():
            print(f"{'*' if fam == ch['primary'] else ' '} {fam} {part}")
            for r in rows:
                print(f"    {r['photos']} photo(s), {r['objects']} objects, {r['queries']} queries: top-1 {p(r['top1'])}  top-5 {p(r['top5'])}  sure: right {p(r['precision'])} coverage {p(r['coverage'])}")


if __name__ == "__main__":
    dict(choose=choose, test=test)[sys.argv[1]](sys.argv[2])
