#!/usr/bin/env python3
""""If footballers had normal jobs" comedy short, episode 1: waiter.
A generic cartoon footballer (no real player) works a restaurant shift.

Usage: python3 footballer.py [output.mp4]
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

W, H, FPS, SR = 1080, 1920, 30, 44100
HOOK, SCENE, END = 2.8, 5.6, 3.4
CAPTIONS = [
    "Your food arrives… with keepy-ups",
    "Delivery from 30 metres",
    "\"Excuse me, this soup is cold\"",
    "Then he books the customer",
    "Customer leaves a tip…",
]
NS = len(CAPTIONS)
TOTAL = HOOK + NS * SCENE + END
FLOOR = 1640

SKIN = (28, 20, 34)
JERSEY = (220, 30, 45)
WHITE = (245, 245, 245)
GOLD = (255, 200, 60)
GUEST = (70, 62, 84)


def sc_start(i):
    return HOOK + i * SCENE


# ------------------------------------------------------------------ rig ----
def vec(a, ln):
    r = math.radians(a)
    return (math.sin(r) * ln, math.cos(r) * ln)


def add(p, q):
    return (p[0] + q[0], p[1] + q[1])


def player(d, x, y, pose, rot=0.0):
    """Draw the footballer. (x, y) = hip position. Angles in degrees, 0 = straight down,
    +90 = pointing right. rot rotates the whole figure around the hip."""
    lean = pose.get("lean", 0)
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def T(p):
        return (x + p[0] * cr - p[1] * sr, y + p[0] * sr + p[1] * cr)

    neck = vec(180 + lean, 290)
    perp = vec(90 + lean, 1)
    shL, shR = add(neck, (-perp[0] * 92, -perp[1] * 92)), add(neck, (perp[0] * 92, perp[1] * 92))
    hipL, hipR = (-48, 0), (48, 0)

    def chain(start, a1, a2, l1, l2):
        k = add(start, vec(a1, l1))
        return start, k, add(k, vec(a2, l2))

    legs = [chain(hipL, *pose["lL"], 190, 195), chain(hipR, *pose["lR"], 190, 195)]
    arms = [chain(shL, *pose["aL"], 140, 135), chain(shR, *pose["aR"], 140, 135)]

    def seg(a, b, w, col):
        a, b = T(a), T(b)
        d.line((*a, *b), fill=col + (255,), width=w)
        for p in (a, b):
            d.ellipse((p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2), fill=col + (255,))

    for hip, knee, foot in legs:
        seg(hip, knee, 62, SKIN)
        seg(knee, foot, 54, JERSEY)                      # socks
        fd = 1 if foot[0] >= knee[0] - 5 else -1
        b0, b1 = T(add(foot, (-20 * fd, 6))), T(add(foot, (52 * fd, 14)))
        d.line((*b0, *b1), fill=(15, 15, 15, 255), width=40)  # boots
    # shorts + jersey + apron
    d.polygon([T((-82, -10)), T((82, -10)), T((90, 80)), T((-90, 80))], fill=WHITE + (255,))
    torso = [T(add(shL, (-perp[0] * 10, -perp[1] * 10))), T(add(shR, (perp[0] * 10, perp[1] * 10))),
             T((70, 0)), T((-70, 0))]
    d.polygon(torso, fill=JERSEY + (255,))
    mid = add(neck, vec(lean, 150))
    d.polygon([T(add(mid, (-70, 0))), T(add(mid, (70, 0))), T((80, 70)), T((-80, 70))], fill=WHITE + (255,))
    if abs(rot) < 20 and abs(lean) < 25:
        num = T(add(neck, vec(lean, 85)))
        d.text(num, "9", font=font(FONT_BLACK, 78), fill=WHITE + (255,), anchor="mm")
    for sh, el, hd in arms:
        seg(sh, el, 52, JERSEY)                           # sleeve
        seg(el, hd, 44, SKIN)
        h = T(hd)
        d.ellipse((h[0] - 27, h[1] - 27, h[0] + 27, h[1] + 27), fill=SKIN + (255,))
    head = add(neck, vec(180 + lean, 85))
    hc = T(head)
    d.ellipse((hc[0] - 66, hc[1] - 70, hc[0] + 66, hc[1] + 66), fill=SKIN + (255,))
    hb = [T(add(head, vec(180 + lean, 30))), T(add(head, vec(180 + lean, 44)))]
    d.line((hb[0][0] - 60, hb[0][1], hb[0][0] + 60, hb[0][1]), fill=WHITE + (255,), width=14)  # headband
    tie = T(add(neck, vec(lean, 6)))
    d.polygon([(tie[0], tie[1]), (tie[0] - 34, tie[1] - 20), (tie[0] - 34, tie[1] + 20)], fill=GOLD + (255,))
    d.polygon([(tie[0], tie[1]), (tie[0] + 34, tie[1] - 20), (tie[0] + 34, tie[1] + 20)], fill=GOLD + (255,))
    return {"footR": T(legs[1][2]), "handR": T(arms[1][2]), "handL": T(arms[0][2]), "head": hc}


STAND = {"lean": 0, "lL": (-6, -2), "lR": (6, 2), "aL": (-14, -6), "aR": (14, 6)}


def walk(ph):
    s = math.sin(ph)
    return {"lean": 4, "lL": (25 * s, 25 * s - 15 * max(0, s)), "lR": (-25 * s, -25 * s - 15 * max(0, -s)),
            "aL": (-25 * s, -10 * s), "aR": (25 * s, 10 * s)}


def guest(d, pose="sit", t=0.0):
    col = GUEST + (255,)
    x, y = 840, 1230
    if pose == "jump":
        y -= abs(math.sin(t * 9)) * 40
    lean = -18 if pose == "shock" else 0
    d.ellipse((x - 58 + lean, y - 250, x + 58 + lean, y - 130), fill=col)
    d.polygon([(x - 85, y - 130), (x + 85, y - 130), (x + 95, y + 60), (x - 95, y + 60)], fill=col)
    if pose in ("jump", "cheer"):
        arms = [((x - 75, y - 110), (x - 140, y - 260)), ((x + 75, y - 110), (x + 140, y - 260))]
    elif pose == "complain":
        wag = 18 * math.sin(t * 10)
        arms = [((x - 75, y - 110), (x - 190, y - 170 + wag)), ((x + 75, y - 110), (x + 90, y + 10))]
    elif pose == "shock":
        arms = [((x - 75, y - 110), (x - 120, y - 200)), ((x + 75, y - 110), (x + 60, y - 210))]
    else:
        arms = [((x - 75, y - 110), (x - 120, y + 20)), ((x + 75, y - 110), (x + 110, y + 20))]
    for a, b in arms:
        d.line((*a, *b), fill=col, width=40)
        d.ellipse((b[0] - 22, b[1] - 22, b[0] + 22, b[1] + 22), fill=col)


def table(d):
    d.rectangle((680, 1290, 700, FLOOR), fill=(60, 35, 25, 255))
    d.rectangle((1000, 1290, 1020, FLOOR), fill=(60, 35, 25, 255))
    d.polygon([(640, 1260), (1060, 1260), (1080, 1330), (620, 1330)], fill=WHITE + (255,))


def plate(d, x, y, ang=0.0):
    d.ellipse((x - 70, y - 16, x + 70, y + 16), fill=(250, 250, 250, 255), outline=(170, 170, 180, 255), width=3)
    dx = math.cos(math.radians(ang)) * 4
    d.chord((x - 42 + dx, y - 46, x + 42 + dx, y + 20), 180, 360, fill=(240, 150, 60, 255))
    d.ellipse((x - 12 + dx, y - 40, x + 4 + dx, y - 26), fill=(110, 190, 80, 255))


def restaurant():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    a = np.linspace(0, 1, FLOOR)[:, None, None]
    wall = np.array([120, 60, 40.0]) * (1 - a) + np.array([200, 110, 60.0]) * a
    img.paste(Image.fromarray(np.repeat(wall, W, axis=1).astype(np.uint8)), (0, 0))
    d = ImageDraw.Draw(img)
    stripes = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stripes)
    for x in range(0, W, 90):
        sd.rectangle((x, 0, x + 40, FLOOR), fill=(255, 220, 180, 22))
    img.alpha_composite(stripes)
    d.rounded_rectangle((120, 520, 520, 900), radius=20, fill=(30, 40, 80, 255), outline=(90, 50, 30, 255), width=18)
    d.line((320, 520, 320, 900), fill=(90, 50, 30, 255), width=12)
    d.ellipse((380, 560, 450, 630), fill=(250, 240, 200, 255))                     # moon in window
    for lx in (300, 780):                                                          # hanging lamps
        d.line((lx, 0, lx, 400), fill=(30, 20, 20, 255), width=6)
        d.chord((lx - 90, 360, lx + 90, 500), 180, 360, fill=(40, 30, 30, 255))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for lx in (300, 780):
        ImageDraw.Draw(glow).ellipse((lx - 220, 380, lx + 220, 900), fill=(255, 210, 140, 70))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(70)))
    # checker floor with perspective
    for r in range(8):
        y0 = FLOOR + (H - FLOOR) * (r / 8) ** 1.3
        y1 = FLOOR + (H - FLOOR) * ((r + 1) / 8) ** 1.3
        for c in range(-6, 7):
            s0, s1 = 0.55 + 0.45 * r / 8, 0.55 + 0.45 * (r + 1) / 8
            xs = [W / 2 + (c + k) * 150 * s for k, s in ((0, s0), (1, s0), (1, s1), (0, s1))]
            col = (235, 225, 210, 255) if (r + c) % 2 else (40, 30, 30, 255)
            d.polygon([(xs[0], y0), (xs[1], y0), (xs[2], y1), (xs[3], y1)], fill=col)
    d.rectangle((0, FLOOR - 14, W, FLOOR), fill=(70, 40, 25, 255))
    return img


# ----------------------------------------------------------------- audio ---
def render_audio(path):
    make_audio(path, TOTAL, [sc_start(i) for i in range(NS)], 2)
    with wave.open(path) as w:
        mix = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32767 * 0.45
    n = len(mix)
    rng = np.random.default_rng(1)

    def put(sig, at, g=1.0):
        s = int(at * SR)
        e = min(n, s + len(sig))
        if 0 <= s < n:
            mix[s:e] += sig[:e - s] * g

    def tt(d):
        return np.arange(int(d * SR)) / SR

    def crowd(at, dur=2.4, g=0.35):
        x = tt(dur)
        nz = rng.standard_normal(len(x))
        nz = np.convolve(nz, np.ones(9) / 9, "same") - np.convolve(nz, np.ones(60) / 60, "same")
        env = np.minimum(1, x / 0.25) * np.exp(-np.maximum(0, x - 0.8) * 1.6)
        put(nz * env * 4, at, g)

    def whistle(at, dur=0.35, g=0.25):
        x = tt(dur)
        put(np.sin(2 * np.pi * 2900 * x) * (0.6 + 0.4 * np.sin(2 * np.pi * 32 * x)) * np.minimum(1, (dur - x) / 0.03), at, g)

    def thump(at, g=0.6):
        x = tt(0.25)
        put(np.sin(2 * np.pi * np.cumsum(60 + 140 * np.exp(-x * 30)) / SR) * np.exp(-x * 14), at, g)

    def tap(at, g=0.35):
        x = tt(0.06)
        put(np.sin(2 * np.pi * 420 * x) * np.exp(-x * 60), at, g)

    s = sc_start(0)
    for k in range(9):
        tap(s + 0.6 + k * 0.5)
    s = sc_start(1)
    thump(s + 1.4, 0.8)
    x = tt(1.1)
    put(np.sin(2 * np.pi * np.cumsum(500 + 900 * x) / SR) * 0.06, s + 1.45)  # whoosh-ish
    crowd(s + 2.7, 2.6, 0.45)
    s = sc_start(2)
    x = tt(0.7)
    put(np.sin(2 * np.pi * np.cumsum(1500 - 1700 * x) / SR) * np.minimum(1, (0.7 - x) / 0.05) * 0.2, s + 2.1)  # slide whistle
    thump(s + 2.75, 0.5)
    crowd(s + 2.9, 1.8, 0.2)
    s = sc_start(3)
    whistle(s + 1.0, 0.18)
    whistle(s + 1.3, 0.18)
    whistle(s + 1.6, 0.6)
    s = sc_start(4)
    for k, f in enumerate((1800, 2400)):
        x = tt(0.5)
        put(np.sin(2 * np.pi * f * x) * np.exp(-x * 7), s + 0.8 + k * 0.08, 0.15)
    crowd(s + 1.9, 3.0, 0.55)
    whistle(TOTAL - END - 0.4, 0.5, 0.2)
    mix = np.tanh(mix * 1.2) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


# ----------------------------------------------------------------- scenes --
def lerp(a, b, k):
    return a + (b - a) * k


def scene(i, lt, d, fx):
    """Draw scene i at local time lt. Returns big-text key to show (or None)."""
    big = None
    if i == 0:  # keepy-ups with the plate
        guest(d, "sit")
        table(d)
        ph = ((lt - 0.6) % 0.5) / 0.5 if lt > 0.6 else 0
        kick = math.exp(-ph * 9) if lt > 0.6 else 0
        pose = dict(STAND, lR=(70 * kick, 25 * kick), aL=(-70, -80), aR=(70, 80))
        pose["lL"] = (-4, 0)
        info = player(d, 380, 1250 + 4 * math.sin(lt * 6), pose)
        fr = info["footR"]
        hgt = 260 * 4 * ph * (1 - ph) if lt > 0.6 else 0
        plate(d, fr[0] + 30, fr[1] - 50 - hgt, ang=lt * 400)
    elif i == 1:  # long kick delivery
        guest(d, "jump" if lt > 2.7 else "sit", lt)
        table(d)
        if lt < 1.2:
            x = lerp(160, 330, lt / 1.2)
            info = player(d, x, 1250 - abs(math.sin(lt * 9)) * 10, walk(lt * 9))
            fr = info["footR"]
            plate(d, fr[0] + 30, fr[1] - 40)
        else:
            k = min(1, (lt - 1.2) / 0.25)
            pose = dict(STAND, lean=-10 * k, lR=(lerp(-20, 95, k), lerp(-30, 100, k)), lL=(-8, 0), aL=(-60, -70), aR=(40, 30))
            info = player(d, 330, 1250, pose)
            if lt < 1.4:
                plate(d, info["footR"][0] + 30, info["footR"][1] - 40)
            else:
                f = min(1, (lt - 1.4) / 1.25)
                sx, sy = 400, 1400
                ex, ey = 850, 1255
                px = lerp(sx, ex, f)
                py = lerp(sy, ey, f) - 650 * 4 * f * (1 - f)
                if f < 1:
                    for k2 in range(5):  # motion trail
                        g = max(0, f - k2 * 0.04)
                        tx = lerp(sx, ex, g)
                        ty = lerp(sy, ey, g) - 650 * 4 * g * (1 - g)
                        fx.ellipse((tx - 30, ty - 10, tx + 30, ty + 10), fill=(255, 255, 255, 90 - k2 * 16))
                plate(d, px, py, ang=f * 1000)
                if f >= 1:
                    big = "goal"
    elif i == 2:  # complaint then the dive
        guest(d, "complain" if lt < 3.2 else "sit", lt)
        table(d)
        plate(d, 860, 1255)
        if lt < 1.9:
            x = lerp(300, 520, min(1, lt / 1.5))
            player(d, x, 1250, walk(lt * 8) if lt < 1.5 else STAND)
        else:
            k = min(1, (lt - 1.9) / 0.7)
            rot = lerp(0, 82, ease_out(k))
            y = lerp(1250, FLOOR - 70, k ** 2)
            x = lerp(520, 470, k)
            roll = math.sin((lt - 2.6) * 12) * 6 if lt > 2.6 else 0
            pose = {"lean": 0, "lL": (lerp(-6, 40, k), lerp(-2, -40, k)), "lR": (lerp(6, 25, k), lerp(2, -80, k)),
                    "aL": (lerp(-14, -100, k), lerp(-6, -140, k)), "aR": (lerp(14, -70, k), lerp(6, -20, k))}
            player(d, x, y, pose, rot=rot + roll)
            if lt > 2.7:
                for k2 in range(3):  # cartoon stars
                    a = lt * 5 + k2 * 2.1
                    sx, sy = 300 + 70 * math.cos(a), FLOOR - 200 + 25 * math.sin(a)
                    fx.regular_polygon((sx, sy, 22), 5, rotation=lt * 200, fill=(255, 230, 80, 255))
                big = "ref"
    elif i == 3:  # yellow card
        guest(d, "shock" if lt > 1.0 else "sit", lt)
        table(d)
        plate(d, 860, 1255)
        k = min(1, max(0, (lt - 0.6) / 0.3))
        pose = dict(STAND, lean=-4, aR=(lerp(14, 165, ease_back(k)), lerp(6, 175, ease_back(k))))
        info = player(d, 520, 1250, pose)
        if k > 0:
            hx, hy = info["handR"]
            wob = 6 * math.sin(lt * 14)
            fx.polygon([(hx - 30 + wob, hy - 110), (hx + 50 + wob, hy - 100), (hx + 40 + wob, hy + 10), (hx - 40 + wob, hy)],
                       fill=(255, 215, 0, 255), outline=(40, 30, 0, 255))
            big = "card" if lt > 1.0 else None
    else:  # tip + knee slide celebration
        guest(d, "cheer" if lt > 2.0 else "sit", lt)
        table(d)
        if 0.6 < lt < 2.4:
            cy = 1250 if lt > 0.8 else lerp(1160, 1250, (lt - 0.6) / 0.2)
            fx.ellipse((930, cy - 30, 990, cy + 30), fill=GOLD + (255,), outline=(150, 100, 0, 255), width=4)
            fx.text((960, cy - 70 - (lt - 0.6) * 40), "+$5", font=font(FONT_BLACK, 54), fill=(120, 255, 120, 255),
                    anchor="mm")
        if lt < 1.6:
            player(d, 200, 1250, STAND)
        else:
            k = min(1, (lt - 1.6) / 1.3)
            x = lerp(200, 560, ease_out(k))
            pose = {"lean": -22, "lL": (62, -88), "lR": (52, -92), "aL": (-150, -170), "aR": (150, 170)}
            player(d, x, FLOOR - 140, pose, rot=-4)
            for k2 in range(6):  # floor skid lines
                fx.line((x - 160 - k2 * 50, FLOOR - 8 + k2 * 4, x - 90 - k2 * 50, FLOOR - 8 + k2 * 4),
                        fill=(255, 255, 255, int(200 * (1 - k))), width=6)
            if lt > 2.0:
                big = "gooal"
    return big


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "output", "10-footballer-waiter.mp4")
    wav = out + ".wav"
    render_audio(wav)
    bg = restaurant()
    maxw = W - 160
    hook = text_block("IF FOOTBALLERS HAD NORMAL JOBS", 104, (255, 255, 255), maxw, stroke=4)
    ep = pill("Episode 1: WAITER", font(FONT_BLACK, 54), (20, 20, 20), (255, 210, 60, 255))
    ball = emoji_img("⚽", 200)
    caps = [pill(c, font(FONT_BOLD, 50), (20, 20, 20), (255, 255, 255, 240)) for c in CAPTIONS]
    bigs = {
        "goal": text_block("GOAL!", 170, (255, 230, 80), 900, stroke=6),
        "ref": text_block("REF?! REF!!", 120, (255, 255, 255), 900, stroke=6),
        "card": text_block("YELLOW CARD", 120, (255, 215, 0), 1000, stroke=6),
        "gooal": text_block("GOOOOAL!!", 160, (255, 230, 80), 1000, stroke=6),
    }
    cry = emoji_img("😭", 140)
    end1 = text_block("Which job should he try next?", 92, (255, 255, 255), maxw, stroke=4)
    end2 = pill("Comment below + follow for Ep. 2", font(FONT_BLACK, 46), (20, 20, 20), (255, 210, 60, 255))
    arrow = emoji_img("👇", 150)
    dim = Image.new("RGBA", (W, H), (0, 0, 0, 120))

    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out,
    ], stdin=subprocess.PIPE)
    big_since = {}
    for fi in range(int(TOTAL * FPS)):
        t = fi / FPS
        frame = bg.copy()
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fxl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d, fx = ImageDraw.Draw(lay), ImageDraw.Draw(fxl)
        if t < HOOK:
            table(d)
            guest(d, "sit")
            player(d, 380, 1250, dict(STAND, aR=(150, 165)))
            frame.alpha_composite(lay)
            frame.alpha_composite(dim)
            paste_center(frame, ball, W / 2, 470 + 20 * abs(math.sin(t * 5)), ease_back(t / 0.4), 1)
            paste_center(frame, hook, W / 2, 760, 0.7 + 0.3 * ease_back((t - 0.15) / 0.5), min(1, t / 0.2))
            paste_center(frame, ep, W / 2, 760 + hook.height / 2 + 70, ease_back((t - 0.6) / 0.4), 1)
        elif t < HOOK + NS * SCENE:
            i = int((t - HOOK) // SCENE)
            lt = t - sc_start(i)
            big = scene(i, lt, d, fx)
            sh = lay.getchannel("A").point(lambda v: 90 if v else 0)
            shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            shadow.putalpha(sh.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(4)).resize((W, H)))
            frame.alpha_composite(shadow, (12, 10))
            frame.alpha_composite(lay)
            frame.alpha_composite(fxl)
            paste_center(frame, caps[i], W / 2 + 240 * (1 - ease_out(lt / 0.35)), 330, 1, min(1, lt / 0.2))
            if big:
                key = (i, big)
                big_since.setdefault(key, t)
                bt = t - big_since[key]
                jit = 4 * math.sin(t * 50) if big in ("gooal", "goal") else 0
                paste_center(frame, bigs[big], W / 2 + jit, 560, 1.4 - 0.4 * ease_back(bt / 0.35), min(1, bt / 0.1))
                if big == "ref":
                    paste_center(frame, cry, 300, FLOOR - 330, ease_back(bt / 0.3), 1)
        else:
            lt = t - (HOOK + NS * SCENE)
            guest(d, "cheer", lt)
            table(d)
            player(d, 420, 1250, dict(STAND, aL=(-140, -170), aR=(140, 170)))
            frame.alpha_composite(lay)
            frame.alpha_composite(dim)
            paste_center(frame, end1, W / 2, 620, 0.7 + 0.3 * ease_back(lt / 0.5), min(1, lt / 0.2))
            paste_center(frame, end2, W / 2, 620 + end1.height / 2 + 70, ease_back((lt - 0.4) / 0.4), 1)
            paste_center(frame, arrow, W / 2, 980 + 20 * math.sin(lt * 6), ease_out((lt - 0.7) / 0.3), 1)
        dd = ImageDraw.Draw(frame)
        dd.rounded_rectangle((60, 120, W - 60, 132), radius=6, fill=(255, 255, 255, 80))
        dd.rounded_rectangle((60, 120, 60 + (W - 120) * t / TOTAL, 132), radius=6, fill=(255, 210, 60, 255))
        assert frame.size == (W, H)
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    with open(os.path.splitext(out)[0] + ".txt", "w") as f:
        f.write("If footballers had normal jobs ⚽ Episode 1: Waiter 😂 Which job should he try next? 👇\n\n"
                "#football #soccer #footballer #funny #comedy #animation #footballfunny #shorts\n")
    print(f"✓ {out} ({TOTAL:.1f}s)")


if __name__ == "__main__":
    main()
