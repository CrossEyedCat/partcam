"""Turn layered renders into photo-like network inputs on the training device."""
import numpy as np
import torch
import torch.nn.functional as F

MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


def backgrounds(n=700, seed=5, N=256) -> np.ndarray:
    """Procedural table tops: plain, grain, wood, cloth, grid, clutter. No third-party pictures."""
    import cv2

    r, out = np.random.default_rng(seed), []

    def noise(sx, sy, octaves=5):
        a = np.zeros((N, N), "f4")
        for o in range(octaves):
            g = r.random((max(2, int(sy * 2**o)), max(2, int(sx * 2**o)))).astype("f4")
            a += cv2.resize(g, (N, N), interpolation=cv2.INTER_CUBIC) / 1.8**o
        return (a - a.min()) / (np.ptp(a) + 1e-6)

    def colour(dark):
        v = r.uniform(0.02, 0.3) if dark else r.uniform(0.25, 0.95)
        s = r.uniform(0, 25) if r.random() < 0.6 else r.uniform(20, 190)
        return cv2.cvtColor(np.uint8([[[r.uniform(0, 180), s, v * 255]]]), cv2.COLOR_HSV2RGB)[0, 0].astype("f4") / 255

    for _ in range(n):
        dark = r.random() < 0.65
        k = r.choice(["plain", "noise", "wood", "cloth", "grid", "clutter"], p=[0.22, 0.2, 0.2, 0.13, 0.08, 0.17])
        a, b = colour(dark), colour(dark)
        b = a + (b - a) * r.uniform(0.05, 0.5)
        t = noise(1, 1, 2) if k == "plain" else noise(3, 3)
        if k == "noise":
            t = noise(r.uniform(2, 30), r.uniform(2, 30))
        elif k == "wood":
            t, b = noise(1.5, r.uniform(12, 50)), a * r.uniform(0.4, 0.85)
        elif k == "cloth":
            y, x = np.mgrid[:N, :N]
            p = r.uniform(2.5, 9)
            t = (np.sin(x * 6.28 / p) * np.sin(y * 6.28 / p) * 0.5 + 0.5) * 0.6 + t * 0.4
        elif k == "grid":
            t, p = t * 0.3, int(r.uniform(14, 60))
            t[::p] = t[:, ::p] = 1
        im = np.ascontiguousarray((a + (b - a) * t[..., None]).astype("f4"))
        if k == "clutter":
            for _ in range(int(r.uniform(4, 22))):
                c, p, s = tuple(float(x) for x in colour(r.random() < 0.5)), r.uniform(0, N, 2), r.uniform(8, 80, 2)
                q = cv2.boxPoints(((float(p[0]), float(p[1])), (float(s[0]), float(s[1])), float(r.uniform(0, 180))))
                cv2.fillPoly(im, [q.astype("i4")], c, cv2.LINE_AA)
        out.append((np.clip(im + r.normal(size=im.shape) * r.uniform(0, 0.02), 0, 1) * 255).astype("u1"))
    return np.array(out)


def linear(hex_colour: str):
    c = np.array([int(hex_colour.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4)]) / 255
    return (c**2.2).tolist()


class Augment:
    def __init__(self, bg: np.ndarray, device, colours=("#f2f2f2",), any_colour=0.06, none=0.035):
        """colours: the filament colours in use (sRGB). any_colour: share of random colours. none: share of empty frames."""
        self.d, self.bg = device, torch.from_numpy(bg).to(device).permute(0, 3, 1, 2)
        self.colours = torch.tensor([linear(c) for c in colours], device=device, dtype=torch.float32)
        self.any, self.none = any_colour, none

    def u(self, n, a, b):
        return torch.rand(n, 1, 1, 1, device=self.d) * (b - a) + a

    @staticmethod
    def warp(t, ang, sc, sh, S, pad="zeros"):
        c, s = torch.cos(ang) / sc, torch.sin(ang) / sc
        th = torch.stack([torch.stack([c, -s, sh[:, 0]], 1), torch.stack([s, c, sh[:, 1]], 1)], 1)
        return F.grid_sample(t, F.affine_grid(th, (len(t), t.shape[1], S, S), align_corners=False), mode="bilinear", padding_mode=pad, align_corners=False)

    def place(self, x, ang, sc, sh, S):
        """Move the layers; outside the render the ground is evenly lit (0.8)."""
        x = self.warp(torch.cat([x[:, :2] - 0.8, x[:, 2:]], 1), ang, sc, sh, S)
        return torch.cat([x[:, :2] + 0.8, x[:, 2:]], 1)

    def shade(self, x):
        n = len(x)
        k, a = self.u(n, 0.15, 1.1), self.u(n, 0.35, 0.9)
        L = k * x[:, :1] + a * x[:, 1:2].clamp(1e-3) ** self.u(n, 0.55, 1.05)
        al = self.colours[torch.randint(len(self.colours), (n,), device=self.d)].view(n, 3, 1, 1) * self.u(n, 0.85, 1.1)
        al = al * (1 + torch.randn(n, 3, 1, 1, device=self.d) * 0.025)
        odd = (torch.rand(n, 1, 1, 1, device=self.d) < self.any).float()
        al = (al * (1 - odd) + odd * torch.rand(n, 3, 1, 1, device=self.d) * 0.9).clamp(0.005, 0.98)
        return al * L + self.u(n, 0, 0.35) * x[:, 2:3], (k * x[:, :1] + a * x[:, 1:2]) / (0.8 * (k + a))

    def __call__(self, x: torch.Tensor, table: torch.Tensor, size: int | None = None):
        """x: uint8 (n, S, S, 4) on the device -> normalised images and the mask of frames without a part."""
        d, n, S = self.d, len(x), size or x.shape[1]
        x = x.permute(0, 3, 1, 2).float() / 255
        tb = table.float().view(n, 1, 1, 1)
        rnd = lambda *s: torch.rand(*s, device=d)
        x = self.place(x, rnd(n) * 6.2832, rnd(n) * 0.5 + 0.6, (rnd(n, 2) - 0.5) * 0.28, S)
        p, g = self.shade(x)
        g = g * tb + (1 - tb)
        b = self.bg[torch.randint(len(self.bg), (n,), device=d)].float() / 255
        b = self.warp(b, rnd(n) * 6.28, rnd(n) * 1.6 + 1.5, (rnd(n, 2) - 0.5) * 0.5, S, "reflection") ** 2.2
        b = b * self.u(n, 0.5, 1.3) * g.clamp(0, 1.5)
        # a neighbouring part at the edge
        side, rr, s2 = rnd(n) * 6.28, rnd(n) * 0.3 + 0.95, rnd(n) * 0.4 + 0.45
        q = self.place(x[torch.randperm(n, device=d)], side * 3, s2, torch.stack([torch.cos(side), torch.sin(side)], 1) * (rr / s2)[:, None], S)
        qm = q[:, 3:4] * (rnd(n) < 0.18).view(n, 1, 1, 1)
        b = b * (1 - qm) + self.shade(q)[0] * qm
        none = rnd(n) < self.none
        m = x[:, 3:4] * (~none).view(n, 1, 1, 1)
        im = b * (1 - m) + p * m
        # fingers: rounded capsules from the edge
        ax = torch.linspace(-1, 1, S, device=d)
        yy, xx = torch.meshgrid(ax, ax, indexing="ij")
        for _ in range(2):
            v3 = lambda t: t.view(n, 1, 1)
            w, t, e, wd, of = v3(rnd(n) < 0.16), v3(rnd(n) * 6.28), v3(rnd(n) * 0.55 + 0.35), v3(rnd(n) * 0.14 + 0.1), v3((rnd(n) - 0.5) * 0.9)
            a, v = xx * torch.cos(t) + yy * torch.sin(t), -xx * torch.sin(t) + yy * torch.cos(t) - of
            dd = torch.where(a > e, v.abs(), torch.sqrt((a - e) ** 2 + v**2)) / wd
            f = (((1 - dd) * 12).clamp(0, 1) * w)[:, None]
            skin = torch.tensor([0.62, 0.36, 0.26], device=d).view(1, 3, 1, 1) * self.u(n, 0.15, 1.2) * (1 + torch.randn(n, 3, 1, 1, device=d) * 0.08)
            im = im * (1 - f) + skin * (1 - 0.45 * dd.clamp(0, 1)[:, None] ** 2) * f
        # camera: exposure, white balance, tone curve, blur or low resolution, noise
        im = (im * self.u(n, 0.55, 1.5) * (1 + torch.randn(n, 3, 1, 1, device=d) * 0.09)).clamp(1e-4, 1.6)
        im = (im / (1 + self.u(n, 0, 0.35) * im)).clamp(0, 1) ** (1 / self.u(n, 1.8, 2.6))
        im = (im - 0.5) * self.u(n, 0.75, 1.3) + 0.5
        k = torch.rand(1).item()
        if k < 0.4:
            z = max(8, int(0.85 * S * 0.2 ** torch.rand(1).item()))
            im = F.interpolate(F.interpolate(im, (z, z), mode="area"), (S, S), mode="bilinear")
        elif k < 0.62:
            sg = torch.rand(1).item() * 1.3 + 0.3
            g1 = torch.exp(-torch.arange(-2, 3, device=d).float() ** 2 / 2 / sg**2)
            g1 = g1 / g1.sum()
            im = F.conv2d(F.pad(im, (2,) * 4, "reflect"), (g1[:, None] * g1[None])[None, None].repeat(3, 1, 1, 1), groups=3)
        im = (im + torch.randn_like(im) * self.u(n, 0, 0.045)).clamp(0, 1)
        return (im - torch.tensor(MEAN, device=d).view(1, 3, 1, 1)) / torch.tensor(STD, device=d).view(1, 3, 1, 1), none
