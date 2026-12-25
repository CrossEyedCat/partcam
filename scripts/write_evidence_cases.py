"""Recorded cases that the Python, JavaScript and Kotlin evidence and crop code must all reproduce -> tests/evidence_cases.json"""
import json
import sys

import numpy as np

sys.path.insert(0, ".")
from partcam import crop, evidence

r = np.random.default_rng(7)
N = 6
PARTS = [dict(size=[40.0, 20, 10], same=[1], mirror=[], shape=[]), dict(size=[40.0, 20, 10], same=[0], mirror=[], shape=[]), dict(size=[17.0, 16, 16], same=[], mirror=[], shape=[3]),
         dict(size=[24.0, 16, 16], same=[], mirror=[], shape=[2]), dict(size=[60.0, 5, 5], same=[], mirror=[5], shape=[]), dict(size=[60.0, 5, 5], same=[], mirror=[4], shape=[])]
SURE = {"1": 5.5, "2": 5.0, "3": 4.0, "none": 0.02}
unit = lambda v: (v / np.linalg.norm(v)).round(5).tolist()
SIDES = [[unit(r.normal(size=8)) for _ in range(4)] for _ in range(N)]


def look(part, side, strength, none=-2.0, crops=2, rival=None, wobble=0.05):
    out = []
    for c in range(crops):
        z = r.normal(size=N + 1) * 0.6
        if part is not None:
            z[part] += strength * (1 - 0.3 * c)
        if rival is not None:
            z[rival] += strength * (1 - 0.3 * c) - 0.4
        z[N] = none
        e = np.array(SIDES[part or 0][side]) + r.normal(size=8) * wobble
        out.append([z.round(4).tolist(), unit(e)])
    return out


def play(camera, steps):
    E, log = evidence.Evidence(PARTS, SURE), []
    for s in steps:
        if s[0] == "look":
            E.look([(np.array(z), np.array(e)) for z, e in s[1]], camera)
        elif s[0] == "length":
            E.length = s[1]
        elif s[0] == "reject":
            E.reject()
        else:
            E.confirm(s[1])
        a = E.answer(camera)
        log.append(a and dict(a, p=round(a["p"], 6), gap=round(a["gap"], 6)))
    return dict(camera=camera, steps=steps, expect=log)


L = lambda *a, **k: ["look", look(*a, **k)]
C = [play(False, [L(4, 0, 9), L(4, 1, 7), L(4, 2, 8)]), play(False, [L(2, 0, 8, rival=3), L(2, 1, 8, rival=3), ["length", 24.2]]), play(False, [L(0, 0, 8), ["reject"], L(3, 0, 5), ["reject"]]),
     play(False, [L(None, 0, 0, none=9.0), L(5, 0, 3)]), play(True, [L(4, 0, 9), L(4, 0, 9), L(4, 0, 8), L(4, 1, 9)]), play(True, [L(4, i % 2, 9) for i in range(4)] + [L(2, 0, 9) for _ in range(5)]),
     play(True, [L(5, 0, 6), L(5, 1, 6), ["confirm", 5], L(5, 0, 6), L(3, 0, 6), L(5, 2, 4)]), play(True, [L(1, 0, 6)] + [L(None, 0, 0, none=9.0)] * 3 + [L(1, 1, 6)]),
     play(False, [L(3, 0, 7), ["confirm", 3], L(3, 0, 1.5, rival=2), L(3, 3, 1.5)]),
     play(False, [L(4, 0, 6, none=4.0), L(4, 1, 9), L(4, 1, 9, none=3.0), L(4, 2, 9)]), play(True, [L(2, 0, 6, none=3.5)] * 4 + [L(2, 1, 9)] * 4)]
pic = (r.integers(0, 256, (9, 13, 3))).astype(np.uint8)
K = [dict(window=w, size=s, expect=crop.crop(pic, *w, size=s).reshape(-1).tolist()) for w, s in (((2, 0, 9), 4), ((-3, -2, 13), 5), ((5, 4, 3), 7), ((0, 0, 8), 8))]
Z = [dict(w=w, h=h, at=at, zooms=[list(q) for q in crop.zooms(w, h, *(at or ()))], places=[list(map(int, q)) for q in crop.places(w, h)]) for w, h, at in ((855, 855, None), (1600, 1200, [420.5, 700.0, 500]), (333, 1001, None))]
json.dump(dict(parts=PARTS, sure=SURE, cases=C, picture=dict(w=13, h=9, rgb=pic.reshape(-1).tolist()), crops=K, windows=Z), open("tests/evidence_cases.json", "w"), separators=(",", ":"))
for c in C:
    print([a and (a["state"], a["seen"], a["top"], a["views"], a["ask"]) for a in c["expect"]])
