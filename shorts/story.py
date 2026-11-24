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
VO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "story_followed")
LINES = [
    "She thought a stranger was following her home.",
    "Every night, Mia walked home alone.",
    "But tonight... a man in a hood was right behind her.",
    "She walked faster. So did he.",
    "She turned the corner, and ran.",
    "He ran too. And then... he shouted her name.",
    "She spun around, ready to call the police...",
    "But he was holding her wallet. She'd dropped it three streets back.",
    "He saw her name on the ID card, and ran all that way to give it back.",
    "Not everyone behind you is a threat.",
]
VO_DUR = [2.847, 2.926, 3.866, 2.586, 2.351, 4.206, 3.004, 4.049, 4.598, 2.586]
SPEEDS = [("hook", 1.0), ("alone", 1.0), ("man", 1.0), ("fast", 1.8), ("run", 3.0), ("shout", 3.0),
          ("stop", 0.0), ("reveal", 0.0), ("thanks", 0.0), ("end", 0.0)]
GAP = [0.3, 0.3, 0.35, 0.3, 0.3, 1.0, 1.1, 0.5, 0.5, 2.6]   # long pauses for "MIA!!", before the twist, and the end card
LEAD = 0.15
# (start, caption, speed of the walk, phase key)
BEATS, _t = [], 0.0
for _k, (_key, _v) in enumerate(SPEEDS):
    BEATS.append((_t, LINES[_k] if _key != "end" else "", _v, _key))
    _t += LEAD + VO_DUR[_k] + GAP[_k]
TOTAL = _t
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


def far_tile(width=2000):
    img = Image.new("RGBA", (width, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(21)
    x = 0
    while x < width:
        bw = int(rng.uniform(150, 260))
        bh = int(rng.uniform(850, 1150))
        d.rectangle((x, FLOOR - bh, x + bw - 6, FLOOR), fill=(16, 18, 36, 255))
        for wy in range(FLOOR - bh + 40, FLOOR - 200, 70):
            for wx in range(x + 20, x + bw - 40, 55):
                if rng.random() < 0.18:
                    d.rectangle((wx, wy, wx + 24, wy + 34), fill=(170, 150, 110, 255))
        x += bw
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
    put(np.sin(2 * np.pi * 330 * x) * np.exp(-x * 6) * 0.2, BEATS[5][0] + LEAD + VO_DUR[5] + 0.1)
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
    voice = np.zeros(n)
    for k, (st, _, _, _) in enumerate(BEATS):
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(VO_DIR, f"line{k}.mp3"),
                              "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
        v = np.frombuffer(raw, np.int16).astype(np.float64) / 32768
        s = int((st + LEAD) * SR)
        e = min(n, s + len(v))
        voice[s:e] += v[:e - s]
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, "same")
    env = np.clip(env / (env.max() + 1e-9) * 3, 0, 1)
    mix = np.tanh(mix * 1.3) * 0.75 * (1 - 0.55 * env) + voice * 1.15
    fade = np.clip((TOTAL - t) / 1.2, 0, 1)
    mix = np.clip(mix, -1, 1) * fade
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
    far = far_tile()
    cap_cache = {}

    def caption(i, k):
        if (i, k) not in cap_cache:
            words = BEATS[i][1].split()
            cap_cache[(i, k)] = text_block(" ".join(words[:k]), 78, (255, 255, 255), W - 140, stroke=5)
        return cap_cache[(i, k)]
    zoom, cam_x, cam_y = 1.0, W / 2, 1000.0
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
        foff = int(scroll * 0.4) % far.width
        frame.alpha_composite(far.crop((foff, 0, foff + W, H)) if foff + W <= far.width else _wrap(far, foff))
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
        breathe = 3 * math.sin(t * 3) if v < 0.05 else 0
        for sx in (mia_x, man_x):  # soft contact shadows
            d.ellipse((sx - 120, FLOOR - 14, sx + 120, FLOOR + 16), fill=(0, 0, 0, 110))

        # Mia
        if v > 0.05:
            mood = "panic" if key in ("fast", "run", "shout") else ("meh" if key == "man" else "neutral")
            m = person(d, mia_x, HIP - abs(math.sin(ph)) * 8 * v, walk_pose(ph, amp, lean), MIA, mood, t=t)
            if key in ("fast", "run", "shout"):  # sweat drop
                sx_, sy_ = m["head"]
                dr = (t * 1.6) % 1
                d.polygon([(sx_ + 62, sy_ - 50 + dr * 40), (sx_ + 50, sy_ - 22 + dr * 40), (sx_ + 74, sy_ - 22 + dr * 40)],
                          fill=(150, 210, 255, int(255 * (1 - dr))))
        else:
            if key == "stop":
                pose = dict(STAND, aR=(150, 160), aL=(-40, -10))
                m = person(d, mia_x, HIP + breathe, pose, MIA, "panic", t=t)
                hx, hy = m["hR"]
                d.rounded_rectangle((hx - 18, hy - 60, hx + 18, hy + 10), radius=6, fill=(20, 20, 30, 255))
            else:
                pose = dict(STAND, aL=(-150 + 110, -150 + 120), aR=(40, 120)) if key == "reveal" else \
                    dict(STAND, aL=(-60, -95), aR=(20, 10))
                m = person(d, mia_x, HIP + breathe, pose, MIA, "happy" if key != "reveal" or lt > 1.0 else "neutral", t=t)
        hx, hy = m["head"]
        sw = 14 * math.sin(ph * 2) * min(v, 1.5)
        lift = 18 * min(v / 3, 1)
        d.ellipse((hx - 112 - lift + sw * 0.3, hy - 40 - lift, hx - 42, hy + 80 - lift + sw), fill=MIA["hair"] + (255,))  # ponytail

        # the hooded man
        if man_x > -200:
            if v > 0.05:
                mm = person(d, man_x, HIP - abs(math.sin(ph + 1.3)) * 8 * v, walk_pose(ph + 1.3, amp, lean), HOOD,
                            "neutral", t=t)
            else:
                k = min(1, lt / 0.4) if key == "stop" else 1
                pose = dict(STAND, aR=(lerp(12, 80, k), lerp(6, 95, k))) if key in ("stop", "reveal") else \
                    dict(STAND, aR=(70, 100), aL=(-12, -6))
                mm = person(d, man_x, HIP + breathe * 0.8, pose, HOOD, "happy" if key in ("reveal", "thanks", "end") else "neutral", t=t)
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
        mia_t = LEAD + VO_DUR[5] + 0.05
        if key == "shout" and lt > mia_t:
            paste_center(frame, shout, man_x + 60, HIP - 380, ease_back((lt - mia_t) / 0.3), 1)
        # camera: push in when he appears, punch in on her spin, pull back on the reveal
        tz, tx, ty, rate = 1.0, W / 2, 1000.0, 0.03
        if key == "man":
            tz, tx, ty = 1.0 + 0.07 * min(1, lt / 3.5), W / 2, 1060
        elif key in ("fast", "run", "shout"):
            tz, tx, ty = 1.07, W / 2 + 10 * math.sin(t * 7) * (v / 3), 1060 + 8 * math.sin(t * 11) * (v / 3)
            rate = 0.08
        elif key == "stop":
            tz, tx, ty, rate = 1.2, mia_x - 60, 980, 0.25
        elif key == "reveal":
            tz, tx, ty, rate = 1.06, 560, 1010, 0.06
        elif key in ("thanks", "end"):
            tz, tx, ty = 1.0, W / 2, 1000
        zoom += (tz - zoom) * rate
        cam_x += (tx - cam_x) * rate
        cam_y += (ty - cam_y) * rate
        if zoom > 1.002:
            cw, ch = W / zoom, H / zoom
            x0 = min(max(cam_x - cw / 2, 0), W - cw)
            y0 = min(max(cam_y - ch / 2, 0), H - ch)
            frame = frame.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
        if key == "stop":
            shake = int(10 * math.exp(-lt * 6) * math.sin(lt * 60))
            frame = Image.fromarray(np.roll(np.asarray(frame), shake, axis=1))
        if BEATS[i][1]:
            nw = len(BEATS[i][1].split())
            k = min(nw, max(1, int((lt - LEAD) / VO_DUR[i] * nw * 1.08) + 1)) if lt > LEAD else 0
            if k:
                paste_center(frame, caption(i, k), W / 2, 460, 1, 1)
        if key == "end":
            paste_center(frame, end1, W / 2, 520, 0.8 + 0.2 * ease_back(lt / 0.5), min(1, lt / 0.3))
            et = lt - LEAD - VO_DUR[9]
            paste_center(frame, end2, W / 2, 520 + end1.height / 2 + 70, ease_back(et / 0.4), 1 if et > 0 else 0)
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
