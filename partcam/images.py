"""Turn a photo or render into a square network input, optionally with the part cut out."""
import cv2
import numpy as np
from PIL import Image, ImageOps

FILL = 128


def load(path) -> np.ndarray:
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (FILL, FILL, FILL, 255))
        im = Image.alpha_composite(bg, im)
    return np.asarray(ImageOps.exif_transpose(im).convert("RGB"))


def cutout(rgb: np.ndarray, work: int = 320) -> np.ndarray:
    """Foreground mask (0/1) without a network: colour distance to the border, refined by GrabCut. Empty if unsure."""
    h, w = rgb.shape[:2]
    k = work / max(h, w)
    s = cv2.resize(rgb, (max(8, round(w * k)), max(8, round(h * k))), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(s, cv2.COLOR_RGB2LAB).astype(np.float32)
    H, W = lab.shape[:2]
    b = max(2, work // 40)
    edge = np.ones((H, W), bool)
    edge[b:-b, b:-b] = False
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    A = np.stack([np.ones_like(xx), xx / W, yy / H, (xx / W) ** 2, (yy / H) ** 2, xx * yy / W / H], -1)
    # smooth background model fitted to the border, a few rounds without outliers (part or shadow touching the edge)
    use = edge.copy()
    for _ in range(4):
        c, *_ = np.linalg.lstsq(A[use], lab[use], rcond=None)
        d = np.linalg.norm(lab - A @ c, axis=-1)
        use = edge & (d <= np.percentile(d[edge], 80))
    noise = np.percentile(d[use], 95) + 1
    t, _ = cv2.threshold(np.clip(d * 2, 0, 255).astype(np.uint8), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    m = (d > max(t / 2, 2 * noise)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m)
    empty = np.zeros((h, w), np.uint8)
    if n < 2:
        return empty
    a = st[1:, 4]
    m = np.isin(lb, 1 + np.flatnonzero(a > 0.15 * a.max())).astype(np.uint8)
    if not 0.004 < m.mean() < 0.9:
        return empty
    g = np.where(m > 0, cv2.GC_PR_FGD, cv2.GC_PR_BGD).astype(np.uint8)
    g[cv2.dilate(m, np.ones((25, 25), np.uint8)) == 0] = cv2.GC_BGD
    g[cv2.erode(m, np.ones((7, 7), np.uint8)) > 0] = cv2.GC_FGD
    if (g == cv2.GC_FGD).any() and (g == cv2.GC_BGD).any():
        cv2.setRNGSeed(0)
        cv2.grabCut(cv2.cvtColor(s, cv2.COLOR_RGB2BGR), g, None, np.zeros((1, 65)), np.zeros((1, 65)), 3, cv2.GC_INIT_WITH_MASK)
        r = np.isin(g, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
        if 0.5 * m.sum() < r.sum() < 2 * m.sum():
            m = r
    m = drop_fingers(s, m, A @ c)
    if not m.any():
        return empty
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_NEAREST)


def drop_fingers(rgb: np.ndarray, m: np.ndarray, bg_lab: np.ndarray) -> np.ndarray:
    """Keep the light, uncoloured part and drop skin and leftover background.

    Assumes the part is white or light grey: the brightest area gives the colour of the light, and skin is redder than that.
    """
    x = cv2.GaussianBlur(rgb, (5, 5), 0).astype(np.float32) / 255
    lin = np.maximum(x, 0.02) ** 2.2
    lum = lin @ np.array([0.21, 0.72, 0.07], np.float32)
    rb, gr = np.log(lin[..., 0] / lin[..., 2]), np.log(lin[..., 1] / lin[..., 0])
    on = m > 0
    ref = on & (lum >= np.percentile(lum[on], 75))
    d_rb, d_gr = rb - np.median(rb[ref]), gr - np.median(gr[ref])
    skin = (d_rb > 0.45) | (d_gr < -0.28)
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    back = np.linalg.norm(lab[..., 1:] - bg_lab[..., 1:], axis=-1) < 0.5 * np.linalg.norm(np.median(lab[ref][:, 1:], 0) - np.median(bg_lab[ref][:, 1:], 0))
    k = (on & ~skin & ~back).astype(np.uint8)
    k = cv2.morphologyEx(k, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(k)
    if n < 2:
        return m
    H, W = k.shape
    big = 1 + int(np.argmax(st[1:, 4]))
    keep = [big]
    for i in range(1, n):
        x0, y0, w, h, a = st[i]
        if i != big and a > 0.06 * st[big, 4] and x0 > 1 and y0 > 1 and x0 + w < W - 1 and y0 + h < H - 1:
            keep.append(i)
    out = cv2.morphologyEx(np.isin(lb, keep).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    return out if out.sum() > 0.08 * m.sum() else m


def render_mask(rgb: np.ndarray) -> np.ndarray:
    """Library renders come on pure white."""
    return (rgb.min(-1) < 250).astype(np.uint8)


def square(rgb: np.ndarray, size: int, mask: np.ndarray | None = None, margin: float = 0.12, fill: int = FILL) -> np.ndarray:
    """Whole picture padded to a square, or the masked part centred on a flat background."""
    h, w = rgb.shape[:2]
    if mask is not None and mask.any():
        ys, xs = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
        y0, y1, x0, x1 = ys[0], ys[-1] + 1, xs[0], xs[-1] + 1
        rgb = np.where(mask[..., None] > 0, rgb, fill).astype(np.uint8)
    else:
        y0, y1, x0, x1, margin = 0, h, 0, w, 0.0
    c = rgb[y0:y1, x0:x1]
    s = round(max(c.shape[:2]) * (1 + 2 * margin))
    out = np.full((s, s, 3), fill, np.uint8)
    y, x = (s - c.shape[0]) // 2, (s - c.shape[1]) // 2
    out[y : y + c.shape[0], x : x + c.shape[1]] = c
    return cv2.resize(out, (size, size), interpolation=cv2.INTER_AREA if s > size else cv2.INTER_CUBIC)
