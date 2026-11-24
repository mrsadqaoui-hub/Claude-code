#!/usr/bin/env python3
"""Mini story with a twist: "She thought a stranger was following her home…"
Original story, caption-narrated, night street that scrolls with the walkers.

Usage: python3 story.py [output.mp4]
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate import FONT_BLACK, FONT_BOLD, ease_back, ease_out, font, paste_center, pill, text_block  # noqa: E402
from intro_extro import person  # noqa: E402

W, H, FPS, SR = 1080, 1920, 30, 44100
FLOOR = 1450
HIP = FLOOR - 300
# (start, caption, speed of the walk, phase key)
BEATS = [
    (0.0, "She thought a stranger was following her home…", 1.0, "hook"),
    (3.0, "Every night, Mia walked home alone.", 1.0, "alone"),
    (6.5, "Tonight, a man in a hood was right behind her.", 1.0, "man"),
    (10.0, "She walked faster. So did he.", 1.8, "fast"),
    (13.5, "She turned the corner and ran…", 3.0, "run"),
    (17.0, "He ran too… and shouted her name.", 3.0, "shout"),
    (20.5, "She spun around, ready to call the police…", 0.0, "stop"),
    (24.0, "…but he was holding HER wallet. She'd dropped it 3 streets back.", 0.0, "reveal"),
    (28.5, "He saw her name on the ID card and ran to give it back.", 0.0, "thanks"),
    (32.0, "", 0.0, "end"),
]
TOTAL = 35.4
MIA = {"shirt": (150, 70, 160), "pants": (40, 40, 60), "hair": (60, 30, 20)}
HOOD = {"shirt": (55, 58, 66), "pants": (30, 30, 36), "hair": (45, 48, 56)}


def beat_at(t):
    i = max(k for k, b in enumerate(BEATS) if b[0] <= t)
    return i, BEATS[i]


def speed_at(t):
    """Smoothly blended walk speed (px/s units are applied later)."""
    i, b = beat_at(t)
    prev = BEATS[i - 1][2] if i else b[2]
    k = min(1, (t - b[0]) / 0.5)
    return prev + (b[2] - prev) * k


# --------------------------------------------------------------- scenery ---
def street_tile(width=2400):
    img = Image.new("RGBA", (width, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(8)
    x = 0
    while x < width:
        bw = int(rng.uniform(220, 380))
        bh = int(rng.uniform(500, 900))
        col = tuple(int(v) for v in rng.uniform(22, 40, 3)) + (255,)
        d.rectangle((x, FLOOR - bh, x + bw - 8, FLOOR), fill=col)
        for wy in range(FLOOR - bh + 50, FLOOR - 120, 95):
            for wx in range(x + 30, x + bw - 60, 80):
                lit = rng.random() < 0.35
                d.rectangle((wx, wy, wx + 40, wy + 55), fill=(255, 210, 120, 255) if lit else (40, 45, 60, 255))
        x += bw
    for lx in range(200, width, 600):  # streetlights
        d.rectangle((lx - 8, FLOOR - 640, lx + 8, FLOOR), fill=(20, 20, 25, 255))
        d.rectangle((lx - 8, FLOOR - 640, lx + 70, FLOOR - 625), fill=(20, 20, 25, 255))
        d.ellipse((lx + 45, FLOOR - 635, lx + 95, FLOOR - 605), fill=(255, 240, 190, 255))
    glow = Image.new("RGBA", (width, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for lx in range(200, width, 600):
        gd.polygon([(lx + 70, FLOOR - 610), (lx - 120, FLOOR), (lx + 260, FLOOR)], fill=(255, 220, 150, 60))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(25)))
    return img


def sky():
    a = np.linspace(0, 1, H)[:, None, None]
    col = np.array([8, 10, 30.0]) * (1 - a) + np.array([30, 35, 70.0]) * a
    img = Image.fromarray(np.repeat(col, W, axis=1).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    d.ellipse((860, 170, 950, 260), fill=(240, 235, 210, 255))
    rng = np.random.default_rng(2)
    for _ in range(80):
        x, y, r = rng.uniform(0, W), rng.uniform(0, 900), rng.uniform(1, 2.5)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 180))
    d.rectangle((0, FLOOR, W, H), fill=(35, 35, 42, 255))
    d.rectangle((0, FLOOR, W, FLOOR + 12), fill=(70, 70, 80, 255))
    return img


def walk_pose(ph, amp, lean=0):
    s = math.sin(ph)
    return {"lean": lean, "lL": (amp * s, amp * s - amp * 0.6 * max(0, s)),
            "lR": (-amp * s, -amp * s - amp * 0.6 * max(0, -s)),
            "aL": (-amp * 0.9 * s, -amp * 0.5 * s - (40 if amp > 35 else 0)),
            "aR": (amp * 0.9 * s, amp * 0.5 * s + (40 if amp > 35 else 0))}


STAND = {"lean": 0, "lL": (-5, -2), "lR": (5, 2), "aL": (-12, -6), "aR": (12, 6)}


# ----------------------------------------------------------------- audio ---
def render_audio(path):
    n = int(TOTAL * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(5)
    mix = np.zeros(n)
    reveal = BEATS[7][0]
    tense = t < reveal
    # suspense drone with slow beating, swelling into the stop
    swell = np.clip(t / 20.5, 0, 1)
    drone = (np.sin(2 * np.pi * 55 * t) + 0.6 * np.sin(2 * np.pi * 55.7 * t) + 0.4 * np.sin(2 * np.pi * 82.4 * t))
    mix += drone * (0.10 + 0.12 * swell) * tense * np.clip((reveal - t) / 0.3, 0, 1)
    # high eerie tone
    mix += np.sin(2 * np.pi * 659 * t + 3 * np.sin(2 * np.pi * 0.3 * t)) * 0.015 * tense

    def put(sig, at, g=1.0):
        s = int(at * SR)
        e = min(n, s + len(sig))
        if 0 <= s < n:
            mix[s:e] += sig[:e - s] * g

    def tt(d):
        return np.arange(int(d * SR)) / SR

    # footsteps that follow the walk speed
    ph = 0.0
    step_t = []
    for fi in range(int(BEATS[6][0] * 100)):
        tm = fi / 100
        v = speed_at(tm)
        ph += v * 0.019  # two steps per 0.95 Hz walk cycle
        if ph >= 1:
            ph -= 1
            step_t.append(tm)
    for k, st in enumerate(step_t):
        x = tt(0.07)
        nz = rng.standard_normal(len(x))
        put(nz * np.exp(-x * 70) * 0.25, st)
        if st > BEATS[2][0]:  # second set of footsteps once he appears
            put(nz[::-1] * np.exp(-x * 70) * 0.18, st + 0.11)
    # heartbeat, faster as it goes
    hb, tm = [], 6.5
    while tm < reveal - 0.3:
        hb.append(tm)
        tm += 0.95 - 0.5 * (tm - 6.5) / (reveal - 6.5)
    for h in hb:
        for off, g in ((0, 0.5), (0.16, 0.35)):
            x = tt(0.15)
            put(np.sin(2 * np.pi * 50 * x) * np.exp(-x * 25), h + off, g)
    # riser and hit into "she spun around"
    x = tt(3.2)
    put(np.sin(2 * np.pi * np.cumsum(200 + 900 * (x / 3.2) ** 2) / SR) * (x / 3.2) ** 2 * 0.12, BEATS[6][0])
    x = tt(1.0)
    put(rng.standard_normal(len(x)) * np.exp(-x * 5) * 0.4 + np.sin(2 * np.pi * 40 * x) * np.exp(-x * 4) * 0.6,
        BEATS[6][0] + 0.05)
    # "MIA!" shout stinger
    x = tt(0.4)
    put(np.sin(2 * np.pi * 330 * x) * np.exp(-x * 6) * 0.2, BEATS[5][0] + 1.2)
    # warm reveal: C major pad + gentle plucks
    chords = [(48, 52, 55, 60, 64), (53, 57, 60, 65, 69), (43, 47, 50, 55, 59), (48, 52, 55, 60, 67)]
    dur = (TOTAL - reveal) / 4
    for k, ch in enumerate(chords):
        x = tt(dur + 0.4)
        env = np.minimum(1, x / 0.4) * np.minimum(1, (dur + 0.4 - x) / 0.5)
        pad = sum(np.sin(2 * np.pi * 440 * 2 ** ((m - 69) / 12) * x) for m in ch)
        put(pad * env * 0.045, reveal + k * dur)
        for q in range(4):
            m = ch[(q * 2) % len(ch)] + 12
            px = tt(0.8)
            put(np.sin(2 * np.pi * 440 * 2 ** ((m - 69) / 12) * px) * np.exp(-px * 5) * 0.12,
                reveal + k * dur + q * dur / 4)
    fade = np.clip((TOTAL - t) / 1.2, 0, 1)
    mix = np.tanh(mix * 1.3) * 0.9 * fade
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


# ------------------------------------------------------------------ main ---
def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "output", "12-story-followed-home.mp4")
    wav = out + ".wav"
    render_audio(wav)
    bg_sky = sky()
    tile = street_tile()
    caps = [text_block(b[1], 74, (255, 255, 255), W - 140, stroke=4) if b[1] else None for b in BEATS]
    shout = pill("MIA!!", font(FONT_BLACK, 70), (20, 20, 20), (255, 255, 255, 250))
    end1 = text_block("Not everyone behind you is a threat.", 84, (255, 230, 150), W - 140, stroke=4)
    end2 = pill("Follow for more stories", font(FONT_BLACK, 54), (20, 20, 20), (255, 220, 90, 255))
    vign = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vign).ellipse((-300, -200, W + 300, H + 200), fill=255)
    vign = vign.filter(ImageFilter.GaussianBlur(160))
    dark = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dark.putalpha(vign.point(lambda v: int((255 - v) * 0.75)))

    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out,
    ], stdin=subprocess.PIPE)
    scroll, ph = 0.0, 0.0
    man_x = -250.0
    for fi in range(int(TOTAL * FPS)):
        t = fi / FPS
        i, (st, _, _, key) = beat_at(t)
        lt = t - st
        v = speed_at(t)
        scroll += v * 260 / FPS
        ph += v * 2 * math.pi * 0.95 / FPS
        frame = bg_sky.copy()
        off = int(scroll) % tile.width
        frame.alpha_composite(tile.crop((off, 0, off + W, H)) if off + W <= tile.width else
                              _wrap(tile, off))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        amp = 18 + 14 * min(v, 3)
        lean = 4 * min(v, 3)
        # the man: off-screen early, closes in, then stops
        if key in ("hook", "man", "fast", "run", "shout"):
            target = {"hook": 230, "man": 230, "fast": 260, "run": 300, "shout": 330}[key]
            man_x += (target - man_x) * 0.06
        elif key == "alone":
            man_x = -250
        elif key in ("stop", "reveal", "thanks", "end"):
            man_x += (320 - man_x) * 0.08
        mia_x = 780

        # Mia
        if v > 0.05:
            mood = "panic" if key in ("fast", "run", "shout") else ("meh" if key == "man" else "neutral")
            m = person(d, mia_x, HIP - abs(math.sin(ph)) * 8 * v, walk_pose(ph, amp, lean), MIA, mood, t=t)
        else:
            if key == "stop":
                pose = dict(STAND, aR=(150, 160), aL=(-40, -10))
                m = person(d, mia_x, HIP, pose, MIA, "panic", t=t)
                hx, hy = m["hR"]
                d.rounded_rectangle((hx - 18, hy - 60, hx + 18, hy + 10), radius=6, fill=(20, 20, 30, 255))
            else:
                pose = dict(STAND, aL=(-150 + 110, -150 + 120), aR=(40, 120)) if key == "reveal" else \
                    dict(STAND, aL=(-60, -95), aR=(20, 10))
                m = person(d, mia_x, HIP, pose, MIA, "happy" if key != "reveal" or lt > 1.0 else "neutral", t=t)
        hx, hy = m["head"]
        d.ellipse((hx - 110, hy - 40, hx - 40, hy + 80), fill=MIA["hair"] + (255,))  # ponytail

        # the hooded man
        if man_x > -200:
            if v > 0.05:
                mm = person(d, man_x, HIP - abs(math.sin(ph + 1.3)) * 8 * v, walk_pose(ph + 1.3, amp, lean), HOOD,
                            "neutral", t=t)
            else:
                k = min(1, lt / 0.4) if key == "stop" else 1
                pose = dict(STAND, aR=(lerp(12, 80, k), lerp(6, 95, k))) if key in ("stop", "reveal") else \
                    dict(STAND, aR=(70, 100), aL=(-12, -6))
                mm = person(d, man_x, HIP, pose, HOOD, "happy" if key in ("reveal", "thanks", "end") else "neutral", t=t)
                if key in ("stop", "reveal", "thanks"):
                    wx, wy = mm["hR"]
                    d.rounded_rectangle((wx - 10, wy - 30, wx + 60, wy + 15), radius=8, fill=(120, 70, 35, 255))
                    d.rectangle((wx + 5, wy - 18, wx + 40, wy - 8), fill=(230, 200, 120, 255))
                    if key == "reveal":
                        pr = 70 + 12 * math.sin(lt * 8)
                        d.ellipse((wx + 25 - pr, wy - 8 - pr, wx + 25 + pr, wy - 8 + pr),
                                  outline=(255, 230, 120, 230), width=8)
            hx2, hy2 = mm["head"]
            d.arc((hx2 - 92, hy2 - 92, hx2 + 92, hy2 + 92), 140, 400, fill=HOOD["shirt"] + (255,), width=26)  # hood
            if key not in ("reveal", "thanks", "end"):  # face hidden in shadow until the reveal
                d.ellipse((hx2 - 72, hy2 - 72, hx2 + 72, hy2 + 72), fill=(12, 12, 16, 235))
        frame.alpha_composite(lay)
        if key in ("reveal", "thanks", "end"):  # warm light on the reveal
            warm = Image.new("RGBA", (W, H), (255, 190, 110, int(40 * min(1, (t - BEATS[7][0]) / 0.6))))
            frame.alpha_composite(warm)
        else:
            frame.alpha_composite(dark)
        if key == "shout" and lt > 1.2:
            paste_center(frame, shout, man_x + 40, HIP - 470, ease_back((lt - 1.2) / 0.3), 1)
        if key == "stop":
            shake = int(10 * math.exp(-lt * 6) * math.sin(lt * 60))
            frame = Image.fromarray(np.roll(np.asarray(frame), shake, axis=1))
        if caps[i] is not None:
            paste_center(frame, caps[i], W / 2 + 0 * lt, 520, 1, min(1, lt / 0.25))
        if key == "end":
            paste_center(frame, end1, W / 2, 520, 0.8 + 0.2 * ease_back(lt / 0.5), min(1, lt / 0.3))
            paste_center(frame, end2, W / 2, 520 + end1.height / 2 + 70, ease_back((lt - 0.5) / 0.4), 1)
        dd = ImageDraw.Draw(frame)
        dd.rounded_rectangle((60, 120, W - 60, 132), radius=6, fill=(255, 255, 255, 80))
        dd.rounded_rectangle((60, 120, 60 + (W - 120) * t / TOTAL, 132), radius=6, fill=(255, 220, 90, 255))
        assert frame.size == (W, H)
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    with open(os.path.splitext(out)[0] + ".txt", "w") as f:
        f.write("She thought a stranger was following her home… wait for the end 💛\n\n"
                "#story #storytime #plottwist #kindness #shortstory #animation #shorts\n")
    print(f"✓ {out} ({TOTAL:.1f}s)")


def lerp(a, b, k):
    return a + (b - a) * k


def _wrap(tile, off):
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    first = tile.width - off
    out.alpha_composite(tile.crop((off, 0, tile.width, H)), (0, 0))
    out.alpha_composite(tile.crop((0, 0, W - first, H)), (first, 0))
    return out


if __name__ == "__main__":
    main()
