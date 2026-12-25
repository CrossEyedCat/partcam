"""Square crops of a picture for the network. Same arithmetic as web/js/crop.js and the Android Crop.kt."""
import numpy as np

ZOOM = (1, 0.72, 0.5, 0.34)
FILL = 128


def _weights(s, size):
    """Share of every source pixel in every output pixel: area average down, linear up. (size, s)"""
    k = s / size
    w = np.zeros((size, s))
    for o in range(size):
        if k >= 1:
            a, b = o * k, (o + 1) * k
            for i in range(int(a), min(s, int(np.ceil(b)))):
                w[o, i] = min(b, i + 1) - max(a, i)
        else:
            c = min(max((o + 0.5) * k - 0.5, 0), s - 1)
            i = int(c)
            w[o, i] = 1 - (c - i)
            if c > i:
                w[o, i + 1] = c - i
    return w / w.sum(1, keepdims=True)


def crop(rgb, x, y, s, size=176):
    """Square with its corner at whole pixel (x, y); what lies outside the picture is grey."""
    h, w = rgb.shape[:2]
    c = np.full((s, s, 3), FILL, np.uint8)
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + s, w), min(y + s, h)
    if x1 > x0 and y1 > y0:
        c[y0 - y : y1 - y, x0 - x : x1 - x] = rgb[y0:y1, x0:x1]
    m = _weights(s, size)
    return np.floor(np.einsum("ai,ijc,bj->abc", m, c.astype(float), m, optimize=True) + 0.5).clip(0, 255).astype(np.uint8)


def zooms(w, h, cx=None, cy=None, side=None):
    """The four square windows (x, y, side) around a point; by default the middle and the whole short side."""
    side = side or min(w, h)
    out = []
    for z in ZOOM:
        s = max(8, int(side * z))
        out.append(((w - s) // 2 if cx is None else int(np.floor(cx - s / 2)), (h - s) // 2 if cy is None else int(np.floor(cy - s / 2)), s))
    return out


def places(w, h):
    """Windows to look for a part that is not in the middle: four sizes, each moved by half its side."""
    m, out = min(w, h), []
    for f in (1, 0.7, 0.5, 0.35):
        s = int(m * f)
        nx, ny = (int(np.ceil((d - s) / (s * 0.5))) + 1 for d in (w, h))
        for j in range(ny):
            for i in range(nx):
                out.append((int((w - s) * i / (nx - 1) + 0.5) if nx > 1 else (w - s) // 2, int((h - s) * j / (ny - 1) + 0.5) if ny > 1 else (h - s) // 2, s))
    return out
