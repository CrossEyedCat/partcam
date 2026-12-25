"""Evidence over several looks at one part. Reference for web/js/evidence.js and the Android Evidence.kt.

All three run the same recorded cases (tests/evidence_cases.json), so a change here needs the same change there.
A "look" is one picture: network outputs (logits, unit embedding) for a few crops of it. Classes are the parts of the set
in order, then "nothing in frame".
"""
import numpy as np

FLOOR = float(np.log(3e-4))  # one look can never rule a part out completely
NONE, MERGE, LIKELY = 0.5, 0.9, 0.55
KNN_WEIGHT, KNN_FROM = 4.0, 0.85  # confirmed looks of earlier parts
SWAP_P, SWAP_POST, SWAP_LOOKS = 0.6, 0.02, 4
MOST_VIEWS, LEAST_FRAMES = 10, 3
EMPTY = 0.02  # most "nothing in frame" that "Likely" and "Sure" allow, when the pack does not say


def softmax(z):
    z = np.asarray(z, float)
    p = np.exp(z - z.max())
    return p / p.sum()


def surest(looks):
    """Of several crops of one picture keep the one with the most certain part. -> dict(i, m, p, e, n, none)"""
    best, lone = None, 1.0
    for i, (z, e) in enumerate(looks):
        p = softmax(z)
        n, q = p[-1], p[:-1]
        lone = min(lone, n)
        m = q.max()
        if best is None or m > best["m"]:
            best = dict(i=i, m=float(m), n=float(n), p=q / max(q.sum(), 1e-9), e=np.asarray(e, float))
    best["none"] = bool(lone > NONE)
    return best


class Evidence:
    def __init__(self, parts, sure):
        """parts: dicts with size (mm, longest first), same, mirror, shape (indices). sure: {"1": gap, "2": gap, "3": gap, "none": limit}"""
        self.parts, self.sure, self.shots = parts, sure, []
        self.clear()

    def clear(self):
        self.views, self.none, self.odd, self.length, self.rejected, self.skip = [], 0, [], 0.0, set(), []

    def look(self, looks, camera=False):
        b = surest(looks)
        if b["none"]:
            self.none += 1
            if camera and self.none >= 3:
                self.clear()
            return b
        self.none = 0
        if camera and self.skip:  # the part that was just confirmed is still there
            if any(float(e @ b["e"]) > MERGE for e in self.skip):
                return b
            self.skip = []
        lp = np.maximum(np.log(np.maximum(b["p"], 1e-30)), FLOOR)
        no = float(np.log(max(b["n"], 1e-9)))
        new = dict(e=b["e"], lp=lp, no=no, n=1)
        if camera and self.views:  # another part was put down without an empty frame between
            if b["m"] > SWAP_P and self.posterior(length=False)[int(np.argmax(b["p"]))] < SWAP_POST:
                self.odd.append(new)
                if len(self.odd) >= SWAP_LOOKS:
                    keep = self.odd[-1:]
                    self.clear()
                    self.views = keep
                return b
            self.odd = []
        near = max(self.views, key=lambda v: float(v["e"] @ b["e"]), default=None)
        if near is not None and float(near["e"] @ b["e"]) > MERGE:  # the same side again: average, do not count twice
            near["n"] += 1
            near["lp"] = near["lp"] + (lp - near["lp"]) / min(near["n"], 6)
            near["no"] += (no - near["no"]) / min(near["n"], 6)
        else:
            self.views = (self.views + [new])[-MOST_VIEWS:]
        return b

    def _sum(self, length, confirmed):
        s = np.zeros(len(self.parts))
        for v in self.views:
            s += v["lp"]
            if confirmed:
                near = {}
                for i, e in self.shots:
                    near[i] = max(near.get(i, -1.0), float(e @ v["e"]))
                for i, d in near.items():
                    s[i] += KNN_WEIGHT * max(0.0, (d - KNN_FROM) / (1 - KNN_FROM))
        if length and self.length:
            for i, p in enumerate(self.parts):
                g = 0.7 + 0.006 * p["size"][0]
                s[i] += max(-12.0, -0.5 * ((p["size"][0] - self.length) / g) ** 2)
        for i in self.rejected:
            s[i] = -1e9
        return s

    def posterior(self, length=True):
        return softmax(self._sum(length, True))

    def twins(self, i):
        return {i, *self.parts[i]["same"]}

    def answer(self, camera=False):
        """-> None without a view, else dict(state sure|likely|unsure, seen, top, p, gap, second, views, ask)"""
        if not self.views or len(self.rejected) >= len(self.parts):
            return None
        n, post, net = len(self.views), self.posterior(), self._sum(True, False)
        order = np.argsort(-post, kind="stable")
        top = int(order[0])
        same = self.twins(top)
        second = next((int(i) for i in order if int(i) not in same and int(i) not in self.rejected), None)
        p = float(sum(post[i] for i in same))
        rest = [net[i] for i in range(len(net)) if i not in same and i not in self.rejected]
        gap = float((max(net[i] for i in same) - max(rest)) / n) if rest else 0.0
        # "nothing in frame" of the chosen crops, geometric mean over the views: a room or a stranger is no part of the set
        seen = float(np.exp(np.mean([v["no"] for v in self.views]))) <= self.sure.get("none", EMPTY)
        sure = seen and gap >= self.sure[str(min(n, 3))] and not self.rejected and (not camera or sum(v["n"] for v in self.views) >= LEAST_FRAMES)
        state = "sure" if sure else "likely" if seen and p > LIKELY else "unsure"
        # parts of one shape in two sizes: a picture without a scale cannot tell them apart, a ruler can.
        # the same question helps when two different parts still fit and one is clearly longer
        ask = []
        if not self.length and not sure:
            ask = [i for i in self.parts[top]["shape"] if i not in self.rejected and post[i] > 0.02]
            if not ask and second is not None and post[second] > 0.1:
                a, b = (self.parts[i]["size"][0] for i in (top, second))
                if abs(a - b) > max(2.0, 0.08 * max(a, b)):
                    ask = [second]
        return dict(state=state, seen=seen, top=top, p=p, gap=gap, second=second, views=n, ask=[top, *ask] if ask else [])

    def reject(self):
        a = self.answer()
        if a:
            self.rejected |= self.twins(a["top"])

    def confirm(self, i):
        """Remember up to four views of part i as examples and start over."""
        e = [v["e"] for v in self.views[-4:]]
        self.shots += [(i, x) for x in e]
        self.clear()
        self.skip = e
