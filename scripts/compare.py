"""After the one test run: paired differences between methods and the most confused pairs of objects.

    python scripts/compare.py trained:resnet retrieval_own retrieval
"""
import collections
import csv
import json
import sys

sys.path.insert(0, ".")
import numpy as np

from partcam import data, protocol as P
from partcam.evaluate import method

title = {r["thingi10k_file_id"]: r["title"] for r in csv.DictReader(open("data/thingiprint/ThingiPrint_CAD/object_metadata.csv", encoding="utf-8-sig"))}
objs, S = data.objects(), {}
for n in sys.argv[1:]:
    ch = json.load(open(f"runs/choice_{n.replace(':', '_')}.json"))
    S[n] = {part: method(n).scores(part, ch["families"][ch["primary"]]["config"]) for part in ("test", "aux")}
    s, y = S[n]["test"]
    c = collections.Counter()
    for t, g in zip(y, s.argmax(1)):
        if t != g:
            c[tuple(sorted((objs[t], objs[g])))] += 1
    print(f"\n{n} ({ch['primary']}): most confused pairs on test photos")
    for (a, b), k in c.most_common(8):
        ph = int(((y == objs.index(a)) | (y == objs.index(b))).sum())
        print(f"  {k:2d} of {ph}  {a} {title[a][:38]!r} / {b} {title[b][:38]!r}")
    acc = np.array([(s[y == i].argmax(1) == i).mean() for i in range(len(objs))])
    print("  objects never right:", int((acc == 0).sum()), " always right:", int((acc == 1).sum()), "of", len(objs))
A = sys.argv[1]
for B in sys.argv[2:]:
    for part in ("test", "aux"):
        (a, y), (b, _) = S[A][part], S[B][part]
        for n in P.VIEWS:
            g, t = P.subsets(y, n)
            d = [(P.rank_of_truth(P.group_scores(s, g), t) == 0).astype(float) for s in (a, b)]
            m, lo, hi = P.bootstrap(d[0] - d[1], np.ones(len(t)), t)
            print(f"{A} minus {B}, {part}, {n} photo(s): top-1 {100 * m:+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}] points")
