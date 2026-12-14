"""Code-drawn cinematic worlds for synth.py. Each *_scene(dur, bpm) returns frame(t) -> HxWx3 uint8.

Drawn at half resolution with numpy, then upscaled: smooth gradients survive it and it keeps renders fast.
"""

import math

import numpy as np
from PIL import Image

W, H = 1080, 1920
w, h = W // 2, H // 2


def _up(a):
    return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC))


def _noise(rng, shape, octaves=5):
    """Smooth fractal noise in [0,1] (sum of upsampled random grids)."""
    out = np.zeros(shape)
    for o in range(octaves):
        n = 2 ** (o + 2)
        g = rng.random((n, n))
        img = Image.fromarray((g * 255).astype(np.uint8)).resize((shape[1], shape[0]), Image.BICUBIC)
        out += np.asarray(img, float) / 255 / (1.7 ** o)
    out -= out.min()
    return out / out.max()


def _stars(rng, n, bright=1.0):
    st = np.zeros((h, w))
    ys, xs = rng.integers(0, h, n), rng.integers(0, w, n)
    st[ys, xs] = rng.uniform(0.3, 1.0, n) * bright
    return st, ys, xs


def aurora_scene(dur, bpm, seed=11):
    """Northern lights over a mountain lake: curtains ripple, stars twinkle, lake mirrors it all."""
    rng = np.random.default_rng(seed)
    hz = int(h * 0.64)            # lake line
    Y, X = np.mgrid[0:hz, 0:w].astype(float)
    yn = Y / hz
    sky = (np.stack([8 + 10 * yn, 12 + 40 * yn ** 2, 35 + 45 * yn ** 1.5], -1))
    st, sy, sx = _stars(rng, 900)
    st = st[:hz]
    tw = rng.uniform(0, 6.28, (hz, w))
    xs = np.arange(w)
    # mountains: far (blue-grey) and near (black) ridges
    def ridge(base, amp, seed2):
        r = np.zeros(w)
        rr = np.random.default_rng(seed2)
        for f in (1.5, 3.7, 8.9, 21):
            r += np.sin(xs / w * math.pi * f + rr.uniform(0, 6)) / f
        r = (r - r.min()) / (r.max() - r.min())
        return base - amp * r
    far, near = ridge(hz - 4, 330, 1), ridge(hz + 1, 170, 2)
    snow = _noise(rng, (hz, w), 4)

    def curtain(t, base, amp, spd, ph, hue):
        y0 = base + amp * (np.sin(xs / w * 5.1 + t * spd + ph) * 0.6 + np.sin(xs / w * 11.3 - t * spd * 1.4 + ph) * 0.3
                           + np.sin(xs / w * 2.2 + t * 0.15) * 0.8)
        d = y0[None, :] - Y                       # >0 above the curtain's lower edge
        up = np.where(d > 0, np.exp(-d / 210), np.exp(-(d / 5) ** 2))
        rays = 0.55 + 0.45 * np.sin(xs / w * 90 + np.sin(xs / w * 7 + t * 0.9 + ph) * 6 + t * 0.6) ** 2
        flick = 0.85 + 0.15 * np.sin(t * 2.3 + xs / w * 13 + ph)
        inten = up * (rays * flick)[None, :]
        tint = np.clip(d / 300, 0, 1)[..., None]   # green low -> violet high
        col = (1 - tint) * np.array(hue[0]) + tint * np.array(hue[1])
        return inten[..., None] * col

    def frame(t):
        beat = (t * bpm / 60) % 1
        s = sky.copy()
        s += curtain(t, hz * 0.66, 60, 0.35, 0.0, ((40, 255, 140), (150, 60, 255))) * 0.9
        s += curtain(t, hz * 0.50, 45, 0.27, 2.1, ((20, 200, 170), (255, 70, 180))) * 0.55
        s += (st * (0.6 + 0.4 * np.sin(tw + t * 3)))[..., None] * 255 * (1 - yn[..., None] * 0.6)
        # mountains
        far_m = Y > far[None, :]
        cap = (Y - far[None, :] < 18 + 30 * snow) & (far[None, :] < hz - 150)
        s[far_m] = s[far_m] * 0.07 + np.array([20, 27, 48])
        s[far_m & cap] += np.array([70, 85, 105])
        s[Y > near[None, :]] = np.array([4, 6, 12])
        # lake: mirrored, rippled, darkened
        lh = h - hz
        ry = np.arange(lh)
        src = np.clip(hz - 1 - ry * 0.9, 0, hz - 1).astype(int)
        shift = (np.sin(ry[:, None] * 0.35 - t * 2.4 + xs[None, :] * 0.02) * (0.6 + ry[:, None] * 0.025)).astype(int)
        cols = np.clip(xs[None, :] + shift, 0, w - 1)
        lake = s[src[:, None], cols] * (0.55 - 0.25 * (ry / lh))[:, None, None]
        lake += np.array([2, 4, 10])
        img = np.concatenate([s, lake], 0)
        img *= 0.97 + 0.03 * math.exp(-beat / 0.2)
        return _up(img)

    return frame


def orbit_scene(dur, bpm, seed=5):
    """A ringed gas giant turning in front of a nebula; camera drifts down as the planet rises, sun flares at the limb."""
    rng = np.random.default_rng(seed)
    Y, X = np.mgrid[0:h, 0:w].astype(float)
    neb = _noise(rng, (h * 2, w * 2), 6)
    neb2 = _noise(rng, (h * 2, w * 2), 5)
    layers = [_stars(rng, n, b) for n, b in ((1400, 0.5), (500, 0.8), (140, 1.2))]
    band_noise = _noise(rng, (256, 512), 5)

    def frame(t):
        p = t / dur
        e = p * p * (3 - 2 * p)               # ease
        img = np.zeros((h, w, 3))
        ox, oy = int(w * 0.3 * p), int(h * 0.25 * e)
        n1 = neb[oy:oy + h, ox:ox + w]
        n2 = neb2[oy:oy + h, ox:ox + w]
        img += (np.clip(n1 - 0.35, 0, 1) ** 1.3)[..., None] * np.array([230, 60, 190])
        img += (np.clip(n2 - 0.4, 0, 1) ** 1.3)[..., None] * np.array([40, 110, 255])
        for i, (st, sy, sx) in enumerate(layers):
            dx = int(t * (4 + 10 * i)) % w
            img += np.roll(st, -dx, 1)[..., None] * 255
        # planet
        cx, cy, R = w * 0.5, h * (1.02 - 0.42 * e), w * 0.36
        dx, dy = (X - cx) / R, (Y - cy) / R
        r2 = dx ** 2 + dy ** 2
        inside = r2 < 1
        z = np.sqrt(np.clip(1 - r2, 0, 1))
        lat = np.arcsin(np.clip(dy, -1, 1))
        lon = np.arctan2(dx, z) + t * 0.1
        bi = ((lat / math.pi + 0.5) * 255).astype(int).clip(0, 255)
        bj = ((lon + math.pi) / (2 * math.pi) * 511).astype(int).clip(0, 511)
        bn = band_noise[bi, bj]
        bands = 0.5 + 0.5 * np.sin(lat * 18 + bn * 4)
        base = np.stack([200 + 50 * bands, 120 + 70 * bands, 80 + 60 * bands], -1) * (0.75 + 0.35 * bn)[..., None]
        L = np.array([-0.6, -0.55, 0.58]); L /= np.linalg.norm(L)
        lam = np.clip(dx * L[0] + dy * L[1] + z * L[2], 0, 1)
        shade = 0.04 + 0.96 * lam ** 0.8
        planet = base * shade[..., None]
        rim = np.exp(-((1 - np.sqrt(np.clip(r2, 0, 4))) / 0.02) ** 2) * (0.3 + lam)
        img = np.where(inside[..., None], planet, img)
        img += rim[..., None] * np.array([120, 170, 255])
        # rings (tilted ellipse), back half hidden by planet, front half drawn over
        ca, sa = math.cos(-0.2), math.sin(-0.2)
        u, v = (X - cx) * ca - (Y - cy) * sa, (X - cx) * sa + (Y - cy) * ca
        rx, ry = u / (R * 2.1), v / (R * 0.62)
        rr = np.sqrt(rx ** 2 + ry ** 2)
        ringd = ((rr > 0.58) & (rr < 1.0)) * (0.55 + 0.45 * np.sin(rr * 70) ** 2) * (1 - 0.6 * ((rr > 0.78) & (rr < 0.81)))
        front = (v > 0) | ~inside
        ring_col = np.array([230, 200, 170]) * (0.35 + 0.65 * np.clip(-(X - cx) / (R * 2) + 0.6, 0, 1))[..., None]
        a = (ringd * front * 0.85)[..., None]
        img = img * (1 - a) + ring_col * a
        # sun flare peeking over the upper-left limb near the end
        fx, fy = cx - R * 0.55, cy - R * 0.84
        fd = np.sqrt((X - fx) ** 2 + (Y - fy) ** 2)
        fl = max(0, (p - 0.55) / 0.45) ** 1.5
        img += (fl * (np.exp(-fd / 18) * 255 + np.exp(-fd / 120) * 90))[..., None] * np.array([1.0, 0.9, 0.75])
        img += (fl * np.exp(-np.abs(Y - fy) / 2.5) * np.exp(-np.abs(X - fx) / 220) * 160)[..., None] * np.array([0.7, 0.8, 1.0])
        return _up(img)

    return frame


SCENES = {"aurora": aurora_scene, "orbit": orbit_scene}
