#!/usr/bin/env python3
""""Guess the Job" short: a silhouette acts out a job while clues appear,
then a 3-2-1 countdown and a reveal with confetti.

Usage: python3 guess_job.py [output.mp4]
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate import (FONT_BLACK, FONT_BOLD, emoji_img, ease_back, ease_out,  # noqa: E402
                      font, make_audio, paste_center, pill, text_block)
from guitar import limb  # noqa: E402

W, H, FPS, SR = 1080, 1920, 30, 44100
HOOK, ACT, COUNT, REVEAL, CTA = 2.6, 6.0, 3.0, 2.2, 3.2
ROUND = ACT + COUNT + REVEAL
INK = (12, 8, 22, 255)

JOBS = [
    {"key": "fire", "name": "FIREFIGHTER", "emoji": "🚒", "bg": (60, 10, 8), "bg2": (200, 60, 20), "rim": (255, 120, 40),
     "clues": ["Wears a heavy helmet", "Runs TOWARD danger", "Uses a LOT of water"]},
    {"key": "astro", "name": "ASTRONAUT", "emoji": "🚀", "bg": (5, 8, 30), "bg2": (30, 70, 160), "rim": (120, 200, 255),
     "clues": ["Works where there's no air", "Floats instead of walking", "Office is 400 km up"]},
    {"key": "chef", "name": "CHEF", "emoji": "🍳", "bg": (40, 22, 8), "bg2": (220, 140, 40), "rim": (255, 210, 120),
     "clues": ["Wears a tall white hat", "Works with fire and knives", "Hears \"Yes, chef!\" all day"]},
]
TOTAL = HOOK + ROUND * len(JOBS) + CTA


def round_start(i):
    return HOOK + i * ROUND


# ------------------------------------------------------------------ audio ---
def render_audio(path, seed=5):
    cuts = [round_start(i) for i in range(len(JOBS))] + [round_start(i) + ACT + COUNT for i in range(len(JOBS))]
    make_audio(path, TOTAL, cuts, seed)
    with wave.open(path) as w:
        mix = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32767 * 0.55
    n = len(mix)
    rng = np.random.default_rng(seed)

    def add(sig, at, g=1.0):
        s = int(at * SR)
        e = min(n, s + len(sig))
        if s < n:
            mix[s:e] += sig[:e - s] * g

    for i, job in enumerate(JOBS):
        st = round_start(i)
        tt = np.arange(int(ACT * SR)) / SR
        fade = np.minimum(1, tt / 0.3) * np.minimum(1, (ACT - tt) / 0.3)
        if job["key"] == "fire":  # hose hiss with a pulsing spray
            nz = rng.standard_normal(len(tt))
            nz = nz - np.convolve(nz, np.ones(3) / 3, "same")
            add(nz * fade * (0.6 + 0.4 * np.sin(tt * 9)) * 0.06, st)
        elif job["key"] == "astro":  # radio beeps
            for k in range(5):
                bt = np.arange(int(0.12 * SR)) / SR
                add(np.sin(2 * np.pi * 1450 * bt) * np.minimum(1, (0.12 - bt) / 0.02) * 0.10, st + 0.6 + k * 1.1)
                add(np.sin(2 * np.pi * 1100 * bt) * np.minimum(1, (0.12 - bt) / 0.02) * 0.08, st + 0.78 + k * 1.1)
        else:  # sizzle crackle
            crack = (rng.random(len(tt)) > 0.997) * rng.uniform(-1, 1, len(tt))
            crack = np.convolve(crack, np.exp(-np.arange(80) / 12), "same")
            add(crack * fade * 0.25, st)
        for k in range(3):  # countdown ticks
            bt = np.arange(int(0.08 * SR)) / SR
            add(np.sin(2 * np.pi * 880 * bt) * np.exp(-bt * 40) * 0.35, st + ACT + k)
        # reveal "ding" chord
        bt = np.arange(int(1.4 * SR)) / SR
        ding = sum(np.sin(2 * np.pi * f * bt) for f in (1046.5, 1318.5, 1568.0)) * np.exp(-bt * 3.5)
        add(ding * 0.16, st + ACT + COUNT)
    mix = np.tanh(mix * 1.1) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


# -------------------------------------------------------------- characters --
def body(d, cx, base_y, oy=0, wide=1.0, legs=True):
    """Generic standing figure; returns shoulder and head anchor points."""
    if legs:
        d.polygon([(cx - 75 * wide, 1300 + oy), (cx + 5, 1300 + oy), (cx - 70, base_y), (cx - 150, base_y)], fill=INK)
        d.polygon([(cx - 5, 1300 + oy), (cx + 75 * wide, 1300 + oy), (cx + 150, base_y), (cx + 70, base_y)], fill=INK)
        d.ellipse((cx - 185, base_y - 25, cx - 55, base_y + 22), fill=INK)
        d.ellipse((cx + 55, base_y - 25, cx + 185, base_y + 22), fill=INK)
    d.polygon([(cx - 140 * wide, 975 + oy), (cx + 140 * wide, 975 + oy), (cx + 105 * wide, 1320 + oy),
               (cx - 105 * wide, 1320 + oy)], fill=INK)
    for sx in (-1, 1):
        x = cx + sx * 110 * wide
        d.ellipse((x - 55, 950 + oy, x + 55, 1060 + oy), fill=INK)
    d.rectangle((cx - 32, 915 + oy, cx + 32, 985 + oy), fill=INK)
    head = (cx, 860 + oy)
    d.ellipse((head[0] - 70, head[1] - 78, head[0] + 70, head[1] + 70), fill=INK)
    return (cx - 120 * wide, 1000 + oy), (cx + 120 * wide, 1000 + oy), head


def draw_fire(lay, t, fx):
    d = ImageDraw.Draw(lay)
    cx = 470
    oy = 4 * math.sin(t * 6)
    ls, rs, head = body(d, cx, 1790, oy)
    hx, hy = head
    d.chord((hx - 95, hy - 110, hx + 95, hy + 40), 180, 360, fill=INK)          # helmet dome
    d.polygon([(hx - 125, hy - 30), (hx + 95, hy - 38), (hx + 160, hy - 10), (hx - 110, hy - 8)], fill=INK)  # brim
    d.rectangle((hx - 12, hy - 125, hx + 12, hy - 95), fill=INK)                  # crest
    noz = (cx + 290, 1060 + oy + 10 * math.sin(t * 2.2))
    limb(d, [ls, (cx - 60, 1180 + oy), (noz[0] - 120, noz[1] + 30)], 52, INK)
    limb(d, [rs, (cx + 170, 1120 + oy), (noz[0] - 30, noz[1] + 10)], 52, INK)
    d.line((noz[0] - 140, noz[1] + 40, noz[0] + 20, noz[1] - 5), fill=INK, width=40)  # nozzle
    hose = [(noz[0] - 140, noz[1] + 40), (cx - 40, 1350), (cx - 160, 1700), (cx - 300, 1920)]
    d.line(hose, fill=INK, width=34, joint="curve")
    # water stream: parabola of droplets
    for k in range(70):
        s = (k / 70 + t * 1.8) % 1
        x = noz[0] + 20 + s * 520
        y = noz[1] - 5 - 420 * s + 520 * s * s + 6 * math.sin(k * 3 + t * 20)
        r = 7 + 9 * s
        fx.ellipse((x - r, y - r, x + r, y + r), fill=(140, 210, 255, int(230 * (1 - s * 0.5))))
    # flames that shrink as the water hits them
    shrink = 1 - 0.55 * min(1, t / ACT)
    for k in range(6):
        bx = 880 + k * 40 - 100
        hgt = (230 + 70 * math.sin(t * 11 + k * 1.7)) * shrink
        col = [(255, 80, 20, 230), (255, 160, 30, 230), (255, 230, 120, 220)][k % 3]
        fx.polygon([(bx - 55, 1560), (bx + 55, 1560), (bx + 10 * math.sin(t * 9 + k), 1560 - hgt)], fill=col)


def draw_astro(lay, t, fx):
    d = ImageDraw.Draw(lay)
    cx = 540
    oy = -60 + 40 * math.sin(t * 1.3)
    d.rounded_rectangle((cx - 120, 960 + oy, cx + 120, 1250 + oy), radius=30, fill=INK)  # backpack
    ls, rs, head = body(d, cx, 1700 + int(oy), oy, wide=1.15, legs=False)
    # floating legs, bent
    sw = 30 * math.sin(t * 1.1)
    limb(d, [(cx - 60, 1300 + oy), (cx - 120 + sw, 1480 + oy), (cx - 90 + sw, 1640 + oy)], 78, INK)
    limb(d, [(cx + 60, 1300 + oy), (cx + 130 - sw, 1470 + oy), (cx + 170 - sw, 1610 + oy)], 78, INK)
    hx, hy = head
    d.ellipse((hx - 120, hy - 125, hx + 120, hy + 110), fill=INK)                  # bubble helmet
    fx.arc((hx - 95, hy - 100, hx + 95, hy + 85), 200, 300, fill=(150, 220, 255, 220), width=10)  # visor glint
    wave_ = 40 * math.sin(t * 2.0)
    limb(d, [ls, (cx - 260, 1040 + oy + wave_), (cx - 330, 880 + oy + wave_ * 1.5)], 66, INK)
    limb(d, [rs, (cx + 250, 1120 + oy - wave_), (cx + 340, 1240 + oy - wave_)], 66, INK)
    # tether to the left edge
    pts = [(cx - 120, 1150 + oy)]
    for k in range(1, 12):
        s = k / 11
        pts.append((cx - 120 - s * 560, 1150 + oy + 120 * math.sin(s * 3.1 + t * 1.5) * s))
    d.line(pts, fill=INK, width=10, joint="curve")


def draw_chef(lay, t, fx):
    d = ImageDraw.Draw(lay)
    cx = 520
    oy = 5 * math.sin(t * 5)
    ls, rs, head = body(d, cx, 1790, oy)
    hx, hy = head
    d.rectangle((hx - 62, hy - 160, hx + 62, hy - 55), fill=INK)                    # toque
    for ox in (-55, 0, 55):
        d.ellipse((hx + ox - 58, hy - 230, hx + ox + 58, hy - 120), fill=INK)
    # pan flip cycle
    cyc = (t % 1.4) / 1.4
    lift = math.sin(min(1, cyc / 0.25) * math.pi) * 60 if cyc < 0.25 else 0
    pan = (cx + 270, 1180 + oy - lift)
    limb(d, [rs, (cx + 190, 1150 + oy), (pan[0] - 130, pan[1] + 10)], 52, INK)
    d.line((pan[0] - 150, pan[1] + 12, pan[0] - 40, pan[1]), fill=INK, width=22)
    d.ellipse((pan[0] - 60, pan[1] - 22, pan[0] + 110, pan[1] + 26), fill=INK)
    limb(d, [ls, (cx - 190, 1150 + oy), (cx - 110, 1260 + oy)], 52, INK)
    d.line((cx - 110, 1260 + oy, cx - 20, 1200 + oy), fill=INK, width=10)          # knife
    # food flying out of the pan
    for k, col in enumerate([(255, 200, 80), (120, 200, 90), (230, 70, 50)]):
        ph = (cyc + k * 0.08) % 1
        if 0.2 < ph < 0.95:
            s = (ph - 0.2) / 0.75
            x = pan[0] + 25 + (k - 1) * 40 * s
            y = pan[1] - 10 - 380 * s + 380 * s * s
            fx.ellipse((x - 22, y - 16, x + 22, y + 16), fill=col + (255,))
    for k in range(4):  # steam
        s = (t * 0.6 + k * 0.25) % 1
        x = pan[0] + 30 + 25 * math.sin(s * 8 + k)
        y = pan[1] - 40 - s * 260
        r = 18 + 30 * s
        fx.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(110 * (1 - s))))
    # counter
    d.rounded_rectangle((60, 1330, 1020, 1420), radius=16, fill=(30, 20, 30, 255))


DRAW = {"fire": draw_fire, "astro": draw_astro, "chef": draw_chef}


def background(c1, c2):
    ys = np.linspace(0, 1, H)[:, None, None]
    col = np.array(c1, float) * (1 - ys) * 0.6 + np.array(c1, float) * 0.4
    col = col + (np.array(c2, float) - col) * np.clip((ys - 0.35) / 0.65, 0, 1) * 0.45
    img = Image.fromarray(np.clip(np.repeat(col, W, axis=1), 0, 255).astype(np.uint8)).convert("RGBA")
    spot = Image.new("L", (W, H), 0)
    ImageDraw.Draw(spot).polygon([(440, 0), (640, 0), (1000, 1800), (80, 1800)], fill=70)
    ImageDraw.Draw(spot).ellipse((160, 1700, 920, 1880), fill=110)
    spot = spot.filter(ImageFilter.GaussianBlur(60))
    light = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    light.putalpha(spot)
    img.alpha_composite(light)
    return img


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "output", "09-guess-the-job.mp4")
    wav = out + ".wav"
    render_audio(wav)

    rng = np.random.default_rng(4)
    stars = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1, 3)) for _ in range(140)]
    bgs = [background(j["bg"], j["bg2"]) for j in JOBS]
    bright = [background(tuple(min(255, int(c * 1.6) + 30) for c in j["bg2"]), j["bg2"]) for j in JOBS]
    maxw = W - 200
    purple = background((40, 20, 70), (120, 50, 160))
    hook = text_block("GUESS THE JOB", 128, (255, 255, 255), maxw)
    hook_sub = pill("3 rounds · can you get them all?", font(FONT_BOLD, 46), (20, 20, 20), (255, 220, 90, 255))
    detective = emoji_img("🕵️", 240)
    clue_imgs = [[pill(f"Clue {k + 1}: {c}", font(FONT_BOLD, 50), (20, 20, 20), (255, 255, 255, 240))
                  for k, c in enumerate(j["clues"])] for j in JOBS]
    round_tags = [pill(f"ROUND {i + 1}/3", font(FONT_BLACK, 48), (20, 20, 20), (255, 220, 90, 255)) for i in range(3)]
    names = [text_block(j["name"], 124, (255, 255, 255), maxw, stroke=5) for j in JOBS]
    emojis = [emoji_img(j["emoji"], 170) for j in JOBS]
    qmark = text_block("?", 220, (255, 255, 255), 300)
    digits = [text_block(str(k), 150, (255, 220, 90), 260) for k in (3, 2, 1)]
    cta = text_block("How many did you get?", 96, (255, 255, 255), maxw)
    cta2 = pill("Comment your score + follow", font(FONT_BLACK, 50), (20, 20, 20), (255, 220, 90, 255))
    arrow = emoji_img("👇", 150)

    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out,
    ], stdin=subprocess.PIPE)

    confetti = []
    crng = np.random.default_rng(9)
    for fi in range(int(TOTAL * FPS)):
        t = fi / FPS
        if t < HOOK:
            frame = purple.copy()
            s = ease_back(t / 0.5)
            paste_center(frame, detective, W / 2, 650 + 15 * math.sin(t * 4), s, min(1, t / 0.2))
            paste_center(frame, hook, W / 2, 920, 0.7 + 0.3 * ease_back((t - 0.2) / 0.5), min(1, max(0, t - 0.2) / 0.2))
            paste_center(frame, hook_sub, W / 2, 920 + hook.height / 2 + 80, ease_back((t - 0.6) / 0.4), 1)
        elif t < HOOK + ROUND * len(JOBS):
            i = int((t - HOOK) // ROUND)
            lt = t - round_start(i)
            job = JOBS[i]
            rv = lt - ACT - COUNT
            if rv >= 0:
                frame = Image.blend(bgs[i], bright[i], min(1, rv / 0.25) * 0.7)
            else:
                frame = bgs[i].copy()
            if job["key"] == "astro":
                sd = ImageDraw.Draw(frame)
                for sx, sy, sr in stars:
                    sd.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(255, 255, 255, 200))
                sd.ellipse((-400, 1650, 1480, 2900), fill=(40, 110, 200, 255))          # Earth below
                sd.arc((-400, 1650, 1480, 2900), 180, 360, fill=(140, 220, 255, 255), width=10)
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            fx_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            DRAW[job["key"]](lay, lt, ImageDraw.Draw(fx_layer))
            mask = lay.getchannel("A").resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(7)).resize((W, H))
            halo = Image.new("RGBA", (W, H), job["rim"] + (0,))
            halo.putalpha(mask.point(lambda v: min(255, int(v * 1.3))))
            frame.alpha_composite(halo)
            frame.alpha_composite(lay)
            frame.alpha_composite(fx_layer)

            if rv < 0:
                paste_center(frame, round_tags[i], W / 2, 290, ease_back(lt / 0.35), 1)
            if lt < 1 / FPS:
                confetti = []
            if rv < 0:
                for k, ci in enumerate(clue_imgs[i]):
                    ct = lt - (0.6 + k * 1.7)
                    if ct > 0:
                        paste_center(frame, ci, W / 2 + 200 * (1 - ease_out(ct / 0.35)), 400 + k * 100, 1,
                                     min(1, ct / 0.2))
            if 0 <= lt - ACT < COUNT:
                ct = lt - ACT
                k = int(ct)
                d = ImageDraw.Draw(frame)
                cx_, cy = 880, 760
                d.ellipse((cx_ - 95, cy - 95, cx_ + 95, cy + 95), fill=(0, 0, 0, 150))
                d.arc((cx_ - 95, cy - 95, cx_ + 95, cy + 95), -90, -90 + 360 * (1 - ct / COUNT),
                      fill=(255, 220, 90, 255), width=14)
                paste_center(frame, digits[k], cx_, cy, 1.3 - 0.3 * ease_out((ct - k) / 0.25), 1)
            if rv >= 0:
                if rv < 1 / FPS:
                    for _ in range(140):
                        confetti.append([crng.uniform(0, W), crng.uniform(-200, 300), crng.uniform(-6, 6),
                                         crng.uniform(2, 9), crng.uniform(0, 6.28),
                                         tuple(int(c) for c in crng.choice(
                                             [(255, 220, 90), (255, 90, 120), (90, 220, 255), (140, 255, 140)]))])
                paste_center(frame, emojis[i], W / 2, 340 + 10 * math.sin(rv * 5), ease_back(rv / 0.4), 1)
                paste_center(frame, names[i], W / 2, 520, 0.6 + 0.4 * ease_back(rv / 0.45), min(1, rv / 0.15))
            elif lt < ACT:
                paste_center(frame, qmark, 880, 760 + 12 * math.sin(lt * 3), 1, 0.25)
        else:
            lt = t - (HOOK + ROUND * len(JOBS))
            if lt < 1 / FPS:
                confetti = []
            frame = purple.copy()
            paste_center(frame, cta, W / 2, 760, 0.7 + 0.3 * ease_back(lt / 0.5), min(1, lt / 0.2))
            paste_center(frame, cta2, W / 2, 760 + cta.height / 2 + 80, ease_back((lt - 0.4) / 0.4), 1)
            paste_center(frame, arrow, W / 2, 1150 + 20 * math.sin(lt * 6), ease_out((lt - 0.7) / 0.3), 1)

        cd = ImageDraw.Draw(frame)
        for c in confetti:
            c[0] += c[2]
            c[1] += c[3]
            c[3] += 0.35
            c[4] += 0.2
            w_ = 12 * abs(math.cos(c[4])) + 3
            cd.rectangle((c[0] - w_, c[1] - 7, c[0] + w_, c[1] + 7), fill=c[5] + (255,))
        confetti = [c for c in confetti if c[1] < H + 40]

        d = ImageDraw.Draw(frame)
        d.rounded_rectangle((60, 120, W - 60, 132), radius=6, fill=(255, 255, 255, 70))
        d.rounded_rectangle((60, 120, 60 + (W - 120) * t / TOTAL, 132), radius=6, fill=(255, 220, 90, 255))
        assert frame.size == (W, H)
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    with open(os.path.splitext(out)[0] + ".txt", "w") as f:
        f.write("Guess the job 🕵️ 3 rounds — how many did you get before the reveal? Comment your score! 👇\n\n"
                "#guessthejob #quiz #riddles #brainteaser #guess #jobs #challenge #shorts\n")
    print(f"✓ {out} ({TOTAL:.1f}s)")


if __name__ == "__main__":
    main()
