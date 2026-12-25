"""How often a photo without a part of the set still gets "Likely" or "Sure", from the network outputs that the site wrote.

    python scripts/eval_strangers.py <name>=<site.json>[:from[:to]] ...

Each photo counts alone, with the empty-scene limit (partcam/evidence.py) and without it.
"""
import collections
import json
import sys

sys.path.insert(0, ".")
import numpy as np

from partcam import evidence, pack

if __name__ == "__main__":
    info, _ = pack.read("web/sample/thingiprint-80.partcam")
    out = []
    for a in sys.argv[1:]:
        name, f = a.split("=")
        f, *cut = f.split(":")
        R = json.load(open(f))[slice(*[int(v) if v else None for v in (cut + ["", ""])[:2]])]
        for limit in (1.0, info["sure"]["none"]):
            n = collections.Counter()
            for r in R:
                E = evidence.Evidence(info["parts"], {**info["sure"], "none": limit})
                E.look([(np.array(z), np.array(e)) for z, e in zip(r["z"], r["e"])])
                n[(E.answer() or {"state": "none"})["state"]] += 1
            out.append(dict(photos=name, count=len(R), limit=limit, **{k: n[k] for k in ("sure", "likely", "unsure", "none")}))
            print(out[-1])
    json.dump(out, open("runs/result_strangers.json", "w"), indent=1)
