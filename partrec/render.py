"""Training renders as separate layers: R key light, G ambient light, B gloss, A part mask (uint8).

The colour, background and exposure are mixed later, during training. Two backends share one random scene:
  gl    OpenGL with shadow maps, hundreds of images per second, needs a GPU
  soft  point splatting in numpy, seconds per image; for tests on machines without a free GPU

    python -m partrec.render <parts folder> <number> <seed> <out prefix> [gl|soft]
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

S, SS, SM, NK, NA = 176, 2, 384, 5, 14
NL = NK + NA


def rot_to(a, b):
    v, c = np.cross(a, b), a @ b
    if c < -0.9999:
        p = np.cross(a, [1, 0, 0])
        p = p if np.linalg.norm(p) > 0.1 else np.cross(a, [0, 1, 0])
        p /= np.linalg.norm(p)
        return 2 * np.outer(p, p) - np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def rand_rot(r):
    w, x, y, z = (lambda q: q / np.linalg.norm(q))(r.normal(size=4))
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def basis(d):
    d = d / np.linalg.norm(d)
    u = np.array([0, 0, 1.0]) if abs(d[2]) < 0.95 else np.array([0, 1.0, 0])
    x = np.cross(u, d)
    x /= np.linalg.norm(x)
    return np.array([x, np.cross(d, x), d])


class Part:
    def __init__(self, folder, info):
        z = np.load(Path(folder) / "mesh" / f"{info['k']}.npz")
        self.v, self.f, self.rest = z["v"], z["f"], np.array(info["rest"], float)
        self.radius = float(np.linalg.norm(self.v, axis=1).max())


def scene(p: Part, r: np.random.Generator, table: bool | None = None) -> dict:
    """Random pose, camera and lights. Lengths are in units of the part radius."""
    table = bool(r.random() < 0.6) if table is None else table
    if table:
        w = p.rest[:, 3] ** 0.5
        w = 0.5 * w / w.sum() + 0.5 / len(w)
        n = p.rest[r.choice(len(w), p=w), :3]
        O = rot_z(r.uniform(0, 2 * math.pi)) @ rot_to(n / np.linalg.norm(n), np.array([0, 0, -1.0]))
        el = math.radians(r.uniform(18, 45) if r.random() < 0.35 else r.uniform(40, 90))
        d = np.array([0, -math.cos(el), math.sin(el)])
    else:
        O, d = rand_rot(r), np.array([0, 0, 1.0])
    O = O / p.radius
    v = p.v[r.choice(len(p.v), min(len(p.v), 1500), replace=False)] @ O.T
    c = (v.min(0) + v.max(0)) / 2
    vr = np.linalg.norm(v - c, axis=1).max()
    fov, fill = math.radians(r.uniform(22, 60)), r.uniform(0.62, 1.02)
    D = max(vr / math.sin(fov / 2) / fill, vr * 1.35)
    B = basis(d)
    eye = c + B[2] * D
    q = (v - eye) @ B.T
    xy = q[:, :2] / -q[:, 2:]
    m, h = (xy.min(0) + xy.max(0)) / 2, max(np.ptp(xy, axis=0)) / 2 / fill
    ne, fa = max(0.02, D - 1.8), D + (30 if table else 3)
    V = np.eye(4)
    V[:3, :3], V[:3, 3] = B, -B @ eye
    Pm = np.array([[1 / h, 0, m[0] / h, 0], [0, 1 / h, m[1] / h, 0], [0, 0, -(fa + ne) / (fa - ne), -2 * fa * ne / (fa - ne)], [0, 0, -1, 0]])
    key = r.normal(size=3)
    key = np.array([key[0], key[1], abs(key[2]) + r.uniform(0.15, 1.5)]) if table else key + B[2] * r.uniform(0.2, 1.5)
    key /= np.linalg.norm(key)
    K = key + r.normal(size=(NK, 3)) * r.choice([0.04, 0.15, 0.4])
    g = np.arange(NA) + 0.5
    ph, cz = g * 2.39996 + r.uniform(0, 6.28), 1 - g / NA * (1.02 if table else 2)
    sz = np.sqrt(np.maximum(0, 1 - cz**2))
    am = np.stack([sz * np.cos(ph), sz * np.sin(ph), np.maximum(cz, 0.03) if table else cz], 1)
    gd = r.normal(size=3)
    aw = np.clip(1 + r.uniform(0, 0.95) * am @ (gd / np.linalg.norm(gd)), 0.05, None)
    L = np.concatenate([K, am])
    L /= np.linalg.norm(L, axis=1, keepdims=True)
    aw = aw / (aw * np.clip(am[:, 2], 0, None)).sum() if table else aw / aw.sum() * 3.2
    LM = np.tile(np.eye(4), (NL, 1, 1))
    for j in range(NL):
        LM[j, :3, :3] = basis(L[j])
        LM[j, 2] *= -1
        LM[j, :3] /= 1.02
    return dict(O=O, M=Pm @ V, eye=eye, L=L, LM=LM, lw=np.concatenate([np.ones(NK), aw]), table=table,
                ground=float((p.v @ O[2]).min()), layer=float(r.choice([0, r.uniform(0.05, 0.35)])), seed=float(r.uniform(0, 100)))


class Soft:
    """Same shading as the GL backend on a dense surface sample. Slow, no driver or GPU needed."""

    def __init__(self, parts, points=300_000, shadow=128):
        self.sm, self.c = shadow, []
        r = np.random.default_rng(0)
        for p in parts:
            t = p.v[p.f].astype(float)
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            a = np.linalg.norm(n, axis=1)
            i = r.choice(len(t), points, p=a / a.sum())
            u = r.random((points, 2))
            u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]
            self.c.append((t[i, 0] + (t[i, 1] - t[i, 0]) * u[:, :1] + (t[i, 2] - t[i, 0]) * u[:, 1:], n[i] / a[i, None]))

    @staticmethod
    def _splat(xy, z, n):
        ix = np.floor((xy * 0.5 + 0.5) * n).astype(int)
        ok = ((ix >= 0) & (ix < n)).all(1)
        buf = np.full(n * n, np.inf)
        flat = ix[:, 1] * n + ix[:, 0]
        np.minimum.at(buf, flat[ok], z[ok])
        return buf, flat, ok

    def _light(self, w, n, sc, maps):
        k = np.zeros((len(w), NL))
        for j in range(NL):
            q = (w + n * 0.006) @ sc["LM"][j][:3, :3].T
            ix = np.floor((q[:, :2] * 0.5 + 0.5) * self.sm).astype(int)
            ok = ((ix >= 0) & (ix < self.sm)).all(1)
            z = np.full(len(w), np.inf)
            z[ok] = maps[j][ix[ok, 1] * self.sm + ix[ok, 0]]
            k[:, j] = z >= q[:, 2] - 0.03
        return k, np.clip(n @ sc["L"].T, 0, None)

    def __call__(self, i, sc):
        p0, n0 = self.c[i]
        w, n = p0 @ sc["O"].T, n0 @ sc["O"].T
        n = n / np.linalg.norm(n, axis=1, keepdims=True)
        view = sc["eye"] - w
        n = np.where((n * view).sum(1, keepdims=True) < 0, -n, n)
        view /= np.linalg.norm(view, axis=1, keepdims=True)
        maps = []
        for j in range(NL):
            q = w @ sc["LM"][j][:3, :3].T
            maps.append(self._splat(q[:, :2], q[:, 2], self.sm)[0])
        out = np.zeros((S * S, 4))
        out[:, :2] = 0.8
        if sc["table"]:
            g = (np.arange(S) + 0.5) / S * 2 - 1
            c = np.stack([*np.meshgrid(g, g), np.zeros((S, S)), np.ones((S, S))], -1).reshape(-1, 4) @ np.linalg.inv(sc["M"]).T
            ray = c[:, :3] / c[:, 3:] - sc["eye"]
            t = (sc["ground"] - sc["eye"][2]) / np.where(np.abs(ray[:, 2]) < 1e-9, 1e-9, ray[:, 2])
            hit = t > 0
            v, d = self._light(sc["eye"] + ray[hit] * t[hit, None], np.tile([0, 0, 1.0], (hit.sum(), 1)), sc, maps)
            d = d * sc["lw"]
            for ch, s in ((0, slice(0, NK)), (1, slice(NK, NL))):
                out[hit, ch] = 0.8 * (d * v)[:, s].sum(1) / np.maximum(d[:, s].sum(1), 1e-4)
        q = np.c_[w, np.ones(len(w))] @ sc["M"].T
        z = q[:, 2] / q[:, 3]
        buf, flat, ok = self._splat(q[:, :2] / q[:, 3:], z, S)
        front = np.flatnonzero(ok)[z[ok] <= buf[flat[ok]]]
        v, d = self._light(w[front], n[front], sc, maps)
        half = view[front][:, None] + sc["L"][None, :NK]
        half /= np.linalg.norm(half, axis=2, keepdims=True)
        gl = np.clip((half * n[front][:, None]).sum(2), 0, None) ** 28
        out[flat[front]] = np.c_[(d * v)[:, :NK].mean(1), (d * v * sc["lw"])[:, NK:].sum(1), (gl * v[:, :NK]).mean(1), np.ones(len(front))]
        return (np.clip(out, 0, 1) * 255).astype("u1").reshape(S, S, 4)[::-1]


VERT = "#version 330\nuniform mat4 m; uniform mat3 o; in vec3 p; out vec3 w; out vec3 q; void main(){w=o*p;q=p;gl_Position=m*vec4(w,1);}"
FRAG = """#version 330
in vec3 w; in vec3 q; out vec4 f; uniform vec3 eye; uniform int gr; uniform mat4 lm[NL]; uniform vec3 ld[NL]; uniform float lw[NL];
uniform sampler2DArray sm; uniform float bias; uniform float lay; uniform mat3 o; uniform float seed;
float h(float x){return fract(sin(x*12.9898+seed)*43758.5453);}
void main(){ vec3 n; if(gr==1) n=vec3(0,0,1); else { n=normalize(cross(dFdx(w),dFdy(w))); if(dot(n,eye-w)<0.) n=-n; }
 float k=0.,a=0.,kn=0.,an=0.,sp=0.; vec3 v=normalize(eye-w);
 for(int i=0;i<NL;i++){ float d=max(dot(n,ld[i]),0.); float vis=1.; vec4 l=lm[i]*vec4(w+n*bias,1); vec3 c=l.xyz*.5+.5;
  if(all(greaterThan(c.xy,vec2(0)))&&all(lessThan(c.xy,vec2(1)))){ float z=texture(sm,vec3(c.xy,float(i))).r; if(z<c.z-0.0015) vis=0.; }
  if(i<NK){ k+=d*vis; kn+=d; sp+=vis*pow(max(dot(n,normalize(v+ld[i])),0.),28.); } else { a+=lw[i]*d*vis; an+=lw[i]*d; } }
 if(gr==1){ f=vec4(.8*k/max(kn,1e-4), .8*a/max(an,1e-4), 0., 0.); return; }
 float z=q.z/0.2; float t=mix(h(floor(z)),h(floor(z)+1.),fract(z))-.5; vec3 up=normalize(o*vec3(0,0,1)); float g=1.+lay*t*(1.-abs(dot(n,up)));
 f=vec4(g*k/float(NK), g*a, sp/float(NK), 1.); }""".replace("NL", str(NL)).replace("NK", str(NK))


class GL:
    """OpenGL backend. NOT RUN YET in this repository: it needs a free GPU."""

    def __init__(self, parts):
        import moderngl
        import OpenGL.GL as gl

        self.gl, self.c = gl, moderngl.create_standalone_context()
        c = self.c
        self.sh = c.program(vertex_shader="#version 330\nuniform mat4 m; uniform mat3 o; in vec3 p; void main(){gl_Position=m*vec4(o*p,1);}", fragment_shader="#version 330\nvoid main(){}")
        self.pr = c.program(vertex_shader=VERT, fragment_shader=FRAG)
        self.vao = []
        for p in parts:
            vb, ib = c.buffer(p.v.astype("f4").tobytes()), c.buffer(p.f.astype("i4").tobytes())
            self.vao.append((c.vertex_array(self.sh, [(vb, "3f", "p")], ib), c.vertex_array(self.pr, [(vb, "3f", "p")], ib)))
        A = gl.GL_TEXTURE_2D_ARRAY
        self.dt = gl.glGenTextures(1)
        gl.glBindTexture(A, self.dt)
        gl.glTexImage3D(A, 0, gl.GL_DEPTH_COMPONENT32F, SM, SM, NL, 0, gl.GL_DEPTH_COMPONENT, gl.GL_FLOAT, None)
        for a, b in ((gl.GL_TEXTURE_MIN_FILTER, gl.GL_NEAREST), (gl.GL_TEXTURE_MAG_FILTER, gl.GL_NEAREST), (gl.GL_TEXTURE_COMPARE_MODE, gl.GL_NONE)):
            gl.glTexParameteri(A, a, b)
        self.fbs = gl.glGenFramebuffers(NL)
        for i in range(NL):
            gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, self.fbs[i])
            gl.glFramebufferTextureLayer(gl.GL_FRAMEBUFFER, gl.GL_DEPTH_ATTACHMENT, self.dt, 0, i)
            gl.glDrawBuffer(gl.GL_NONE)
            gl.glReadBuffer(gl.GL_NONE)
        n = S * SS
        self.fb = c.framebuffer([c.texture((n, n), 4)], c.depth_renderbuffer((n, n)))
        self.quad = c.buffer(reserve=48)
        self.gv = c.vertex_array(self.pr, [(self.quad, "3f", "p")], c.buffer(np.array([0, 1, 2, 0, 2, 3], "i4").tobytes()))
        c.enable(moderngl.DEPTH_TEST)

    def __call__(self, i, sc):
        gl, f4 = self.gl, lambda a: np.ascontiguousarray(a, "f4").tobytes()
        sv, pv = self.vao[i]
        self.sh["o"].write(f4(sc["O"].T))
        for j in range(NL):
            gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, self.fbs[j])
            gl.glViewport(0, 0, SM, SM)
            gl.glClear(gl.GL_DEPTH_BUFFER_BIT)
            self.sh["m"].write(f4(sc["LM"][j].T))
            sv.render()
        self.fb.use()
        self.fb.clear(0.8, 0.8, 0, 0)
        gl.glActiveTexture(gl.GL_TEXTURE0)
        gl.glBindTexture(gl.GL_TEXTURE_2D_ARRAY, self.dt)
        u = self.pr
        u["sm"].value, u["gr"].value, u["bias"].value = 0, 0, 0.006
        u["lay"].value, u["seed"].value, u["eye"].value = sc["layer"], sc["seed"], tuple(sc["eye"])
        for k, v in (("m", sc["M"].T), ("lm", sc["LM"].transpose(0, 2, 1)), ("ld", sc["L"]), ("lw", sc["lw"]), ("o", sc["O"].T)):
            u[k].write(f4(v))
        pv.render()
        if sc["table"]:
            self.quad.write(f4(np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]]) * 40 + [0, 0, sc["ground"]]))
            u["o"].write(f4(np.eye(3)))
            u["gr"].value = 1
            self.gv.render()
        a = np.frombuffer(self.fb.read(components=4), "u1").reshape(S * SS, S * SS, 4)[::-1].astype("u2")
        return ((a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) >> 2).astype("u1")


def render(folder, n, seed, out, backend="gl", log=print):
    info = json.loads((Path(folder) / "parts.json").read_text())
    parts = [Part(folder, i) for i in info]
    draw, r = {"gl": GL, "soft": Soft}.get(backend, backend)(parts), np.random.default_rng(seed)
    X = np.lib.format.open_memmap(f"{out}_x.npy", "w+", "u1", (n, S, S, 4))
    Y = np.zeros((n, 2), "i4")  # part, lies on a table
    order = np.concatenate([r.permutation(len(parts)) for _ in range(n // len(parts) + 1)])[:n]
    t = time.time()
    for j, i in enumerate(order):
        sc = scene(parts[i], r)
        X[j], Y[j] = draw(int(i), sc), (i, sc["table"])
        if j % 2000 == 1999:
            log(f"{j + 1} of {n}, {(j + 1) / (time.time() - t):.0f} img/s")
    X.flush()
    np.save(f"{out}_y.npy", Y)


if __name__ == "__main__":
    render(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else "gl")
