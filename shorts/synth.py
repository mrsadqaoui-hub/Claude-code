"""Synthetic reels: every frame is drawn in code (no stock footage, no AI credits).

    python3 synth.py [key]

Scenes:
  neon    synthwave drive: striped retro sun, neon mountains, scrolling glow grid,
          twinkling stars; grid and sun pulse on the music's beat.
  aurora  northern lights rippling over mountains, mirrored in a lake (scenes.py)
  orbit   ringed gas giant rising through a nebula, sun flare at the limb (scenes.py)
Music: original synthwave track from music.py.
"""

import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from music import STYLES, soundtrack  # noqa: E402
from reel_maker import FPS, H, HERE, W  # noqa: E402
from scenes import SCENES  # noqa: E402

REELS = {
    "neon": {
        "out": "51-neon-drive", "dur": 16.0, "music": "synthwave",
        "caption": "POV: you're driving into 1986 🌆🎶 Turn the volume up 🔊",
        "hashtags": ["#synthwave", "#retrowave", "#80s", "#aesthetic", "#vibes", "#shorts"],
    },
    "aurora": {
        "out": "52-northern-lights", "dur": 16.0, "music": "ambient", "seed": 21, "scene": "aurora",
        "caption": "Imagine camping here tonight 🌌💚 Northern lights over a silent lake",
        "hashtags": ["#northernlights", "#aurora", "#nightsky", "#relaxing", "#aesthetic", "#shorts"],
    },
    "orbit": {
        "out": "53-planet-rise", "dur": 16.0, "music": "cinematic", "seed": 3, "scene": "orbit",
        "caption": "Planet rise 🪐✨ Would you take a one-way ticket?",
        "hashtags": ["#space", "#planet", "#universe", "#cinematic", "#scifi", "#shorts"],
    },
}


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def neon_scene(dur, bpm, seed=3):
    rng = np.random.default_rng(seed)
    hz = 1180  # horizon
    spb = 60.0 / bpm

    # static sky gradient
    y = np.linspace(0, 1, hz)[:, None]
    top, mid, low = np.array([10, 2, 30]), np.array([70, 10, 90]), np.array([255, 70, 140])
    sky = np.where(y < 0.6, top + (mid - top) * (y / 0.6), mid + (low - mid) * ((y - 0.6) / 0.4))
    sky = np.repeat(sky[:, None, :], W, axis=1).reshape(hz, W, 3)
    stars = [(int(rng.uniform(0, W)), int(rng.uniform(0, hz * 0.6)), rng.uniform(0.5, 2.2), rng.uniform(0, 6.28))
             for _ in range(170)]

    # mountain ridges (two layers), from summed sines
    xs = np.arange(0, W + 1, 6)

    def ridge(base, amp, ph):
        r = sum(np.sin(xs / W * math.pi * f + p) / f for f, p in ((1.3, ph), (3.1, ph * 2), (7.7, ph * 3), (15, ph)))
        return base - amp * (r - r.min()) / (r.max() - r.min())
    far, near = ridge(hz - 10, 260, 0.7), ridge(hz + 2, 170, 2.1)

    sun_c, sun_r = (W // 2, 930), 340
    sy = np.arange(-sun_r, sun_r)
    sun_grad = [lerp((255, 236, 110), (255, 40, 150), (v + sun_r) / (2 * sun_r)) for v in sy]

    def frame(t):
        beat = (t / spb) % 1.0
        pulse = math.exp(-beat / 0.18)
        img = Image.fromarray(np.concatenate([sky, np.zeros((H - hz, W, 3))]).astype(np.uint8))
        d = ImageDraw.Draw(img)
        for sx, syy, sz, ph in stars:
            b = 0.5 + 0.5 * math.sin(t * sz * 2 + ph)
            c = int(120 + 135 * b)
            d.ellipse((sx - sz, syy - sz, sx + sz, syy + sz), fill=(c, c, min(255, c + 30)))

        # sun with glow and moving stripes
        glow = Image.new("RGB", (W, H))
        gd = ImageDraw.Draw(glow)
        rr = sun_r + 60 + 25 * pulse
        gd.ellipse((sun_c[0] - rr, sun_c[1] - rr, sun_c[0] + rr, sun_c[1] + rr), fill=(255, 60, 150))
        glow = glow.filter(ImageFilter.GaussianBlur(90))
        img = Image.fromarray(np.clip(np.asarray(img, np.int16) + np.asarray(glow, np.int16) * 0.8, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        cx, cy = sun_c
        for i, v in enumerate(sy):
            yy = cy + v
            half = math.sqrt(max(0, sun_r ** 2 - v ** 2))
            if v > -150:  # stripes in lower part, drifting down
                band = ((v + 150 + t * 40) % 60)
                gap = 4 + 24 * (v + 150) / (sun_r + 150)
                if band < gap:
                    continue
            d.line((cx - half, yy, cx + half, yy), fill=sun_grad[i])

        # mountains
        d.polygon([(0, H)] + list(zip(xs, far)) + [(W, H)], fill=(40, 8, 70))
        d.line(list(zip(xs, far)), fill=(170, 60, 255), width=3)
        d.polygon([(0, H)] + list(zip(xs, near)) + [(W, H)], fill=(18, 4, 40))
        d.line(list(zip(xs, near)), fill=(255, 70, 200), width=3)

        # ground + perspective grid
        d.rectangle((0, hz, W, H), fill=(8, 0, 22))
        grid = Image.new("RGB", (W, H))
        g = ImageDraw.Draw(grid)
        col = lerp((0, 200, 255), (255, 80, 230), 0.5 + 0.5 * math.sin(t * 0.6))
        bright = lerp((0, 0, 0), col, 0.65 + 0.35 * pulse)
        speed = 2.2
        for k in range(1, 40):
            z = (k - (t * speed) % 1.0)
            if z <= 0.05:
                continue
            yy = hz + 520 / z
            if yy > H:
                continue
            g.line((0, yy, W, yy), fill=bright, width=max(1, int(6 / z)))
        for k in range(-24, 25):
            g.line((W / 2 + k * 18, hz, W / 2 + k * 260, H), fill=bright, width=3)
        g.line((0, hz, W, hz), fill=(255, 120, 220), width=4)
        blur = grid.filter(ImageFilter.GaussianBlur(10))
        out = np.asarray(img, np.int16) + np.asarray(grid, np.int16) + np.asarray(blur, np.int16) * 1.6
        # fog at horizon
        fog = np.zeros((H, 1, 1))
        yy = np.arange(H)[:, None, None]
        fog = np.exp(-((yy - hz) / 90.0) ** 2) * (70 + 50 * pulse)
        out = out + fog * np.array([1.0, 0.3, 0.8])
        # slight vignette
        return np.clip(out, 0, 255).astype(np.uint8)

    return frame


def render(key):
    cfg = REELS[key]
    dur = cfg["dur"]
    bpm = STYLES[cfg["music"]]["bpm"]
    out = os.path.join(HERE, "output", cfg["out"] + ".mp4")
    wav = out + ".wav"
    soundtrack(wav, dur, [], cfg["music"], seed=cfg.get("seed", 7))
    frame = SCENES[cfg["scene"]](dur, bpm) if "scene" in cfg else neon_scene(dur, bpm)
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out,
    ], stdin=subprocess.PIPE)
    n = int(dur * FPS)
    for k in range(n):
        im = frame(k / FPS)
        fade = min(1.0, k / 12, (n - 1 - k) / 24)
        ff.stdin.write((im * fade).astype(np.uint8).tobytes() if fade < 1 else im.tobytes())
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    with open(os.path.join(HERE, "output", cfg["out"] + ".txt"), "w") as f:
        f.write(cfg["caption"] + "\n\n" + " ".join(cfg["hashtags"])
                + "\n\nVisuals: generated in code. Music: original composition (copyright-free)\n")
    print(f"✓ {out} ({dur:.1f}s)")


if __name__ == "__main__":
    for k in (sys.argv[1:] or list(REELS)):
        render(k)
