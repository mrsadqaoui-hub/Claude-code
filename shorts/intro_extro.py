#!/usr/bin/env python3
""""Introvert vs Extrovert" relatable split-screen comedy short.
Two original cartoon characters react to the same four situations.

Usage: python3 intro_extro.py [output.mp4]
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
HW = W // 2
HOOK, SCENE, END = 2.6, 5.6, 3.4
SCENES = ["When the phone rings", "At a party", "When plans get cancelled", "Their weekend"]
NS = len(SCENES)
TOTAL = HOOK + NS * SCENE + END
FLOOR = 1500
SKIN = (232, 180, 140)
INTRO = {"shirt": (70, 110, 200), "pants": (40, 45, 70), "hair": (40, 30, 30), "bg": ((25, 35, 70), (60, 80, 140))}
EXTRO = {"shirt": (255, 130, 40), "pants": (60, 50, 90), "hair": (150, 60, 30), "bg": ((90, 40, 20), (220, 120, 60))}


def sc_start(i):
    return HOOK + i * SCENE


def vec(a, ln):
    r = math.radians(a)
    return (math.sin(r) * ln, math.cos(r) * ln)


def add(p, q):
    return (p[0] + q[0], p[1] + q[1])


def person(d, x, y, pose, look, mood="neutral", s=0.8, rot=0.0, t=0.0):
    """Cartoon person. (x, y) = hip. Angles: 0 = down, +90 = right. Returns key points."""
    lean = pose.get("lean", 0)
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def T(p):
        return (x + (p[0] * cr - p[1] * sr) * s, y + (p[0] * sr + p[1] * cr) * s)

    neck = vec(180 + lean, 290)
    perp = vec(90 + lean, 1)
    shL, shR = add(neck, (-perp[0] * 88, -perp[1] * 88)), add(neck, (perp[0] * 88, perp[1] * 88))

    def chain(st, a1, a2, l1, l2):
        k = add(st, vec(a1, l1))
        return st, k, add(k, vec(a2, l2))

    legs = [chain((-45, 0), *pose["lL"], 185, 190), chain((45, 0), *pose["lR"], 185, 190)]
    arms = [chain(shL, *pose["aL"], 140, 130), chain(shR, *pose["aR"], 140, 130)]

    def seg(a, b, w, col):
        a, b = T(a), T(b)
        w = max(2, int(w * s))
        d.line((*a, *b), fill=col + (255,), width=w)
        for p in (a, b):
            d.ellipse((p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2), fill=col + (255,))

    for hip, knee, foot in legs:
        seg(hip, knee, 66, look["pants"])
        seg(knee, foot, 60, look["pants"])
        f = T(foot)
        d.ellipse((f[0] - 40 * s, f[1] - 14 * s, f[0] + 48 * s, f[1] + 22 * s), fill=(30, 30, 30, 255))
    d.polygon([T(add(shL, (-perp[0] * 12, -perp[1] * 12))), T(add(shR, (perp[0] * 12, perp[1] * 12))),
               T((78, 20)), T((-78, 20))], fill=look["shirt"] + (255,))
    for sh, el, hd in arms:
        seg(sh, el, 56, look["shirt"])
        seg(el, hd, 46, SKIN)
    hands = [T(a[2]) for a in arms]
    head = T(add(neck, vec(180 + lean, 95)))
    r = 88 * s
    d.ellipse((head[0] - r, head[1] - r, head[0] + r, head[1] + r), fill=SKIN + (255,))
    d.chord((head[0] - r - 4, head[1] - r - 10, head[0] + r + 4, head[1] + r * 0.5), 180, 360,
            fill=look["hair"] + (255,))
    face(d, head, r, mood, t)
    return {"head": head, "hL": hands[0], "hR": hands[1]}


def face(d, c, r, mood, t):
    x, y = c
    ex, ey, er = r * 0.38, y + r * 0.12, r * 0.2
    blink = (t % 3.1) < 0.12
    for sx in (-1, 1):
        cx = x + sx * ex
        if mood == "happy":
            d.arc((cx - er, ey - er, cx + er, ey + er), 200, 340, fill=(30, 20, 20, 255), width=max(3, int(r * 0.09)))
        elif blink and mood not in ("panic",):
            d.line((cx - er, ey, cx + er, ey), fill=(30, 20, 20, 255), width=max(3, int(r * 0.08)))
        else:
            big = 1.35 if mood == "panic" else 1.0
            d.ellipse((cx - er * big, ey - er * big, cx + er * big, ey + er * big), fill=(255, 255, 255, 255))
            pr = er * (0.45 if mood == "panic" else 0.6)
            px = cx + (er * 0.3 * math.sin(t * 7) if mood == "panic" else 0)
            d.ellipse((px - pr, ey - pr, px + pr, ey + pr), fill=(30, 20, 20, 255))
        if mood == "sad":
            d.line((cx - er * sx * 1.2, ey - er * 1.6, cx + er * sx * 0.8, ey - er * 2.2), fill=(30, 20, 20, 255),
                   width=max(3, int(r * 0.07)))
    my = y + r * 0.55
    mw = r * 0.38
    if mood == "happy":
        d.chord((x - mw, my - mw * 0.9, x + mw, my + mw * 0.9), 0, 180, fill=(120, 30, 40, 255))
    elif mood == "sad":
        d.arc((x - mw * 0.8, my - 2, x + mw * 0.8, my + mw), 200, 340, fill=(60, 20, 20, 255), width=max(3, int(r * 0.08)))
    elif mood == "panic":
        o = mw * (0.45 + 0.1 * math.sin(t * 12))
        d.ellipse((x - o, my - o, x + o, my + o), fill=(90, 20, 30, 255))
    elif mood == "meh":
        d.line((x - mw * 0.6, my, x + mw * 0.6, my), fill=(60, 20, 20, 255), width=max(3, int(r * 0.08)))
    else:
        d.arc((x - mw * 0.7, my - mw * 0.6, x + mw * 0.7, my + mw * 0.3), 20, 160, fill=(60, 20, 20, 255),
              width=max(3, int(r * 0.08)))


STAND = {"lean": 0, "lL": (-5, -2), "lR": (5, 2), "aL": (-12, -6), "aR": (12, 6)}


def side_bg(c1, c2):
    a = np.linspace(0, 1, FLOOR)[:, None, None]
    wall = np.array(c1, float) * (1 - a) + np.array(c2, float) * a
    img = Image.new("RGBA", (HW, H), (0, 0, 0, 255))
    img.paste(Image.fromarray(np.repeat(wall, HW, axis=1).astype(np.uint8)), (0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((0, FLOOR, HW, H), fill=tuple(int(v * 0.45) for v in c2) + (255,))
    d.rectangle((0, FLOOR, HW, FLOOR + 10), fill=tuple(int(v * 0.7) for v in c2) + (255,))
    return img


def bubble(d, x, y, text, fnt, fill=(255, 255, 255, 255)):
    tw = d.textlength(text, font=fnt)
    w, h = tw + 50, fnt.size + 40
    d.rounded_rectangle((x - w / 2, y - h / 2, x + w / 2, y + h / 2), radius=h / 2, fill=fill)
    d.polygon([(x - 20, y + h / 2 - 4), (x + 10, y + h / 2 - 4), (x - 30, y + h / 2 + 30)], fill=fill)
    d.text((x, y), text, font=fnt, fill=(20, 20, 20, 255), anchor="mm")


def phone(d, x, y, buzz, t):
    j = 5 * math.sin(t * 60) * buzz
    d.rounded_rectangle((x - 28 + j, y - 50, x + 28 + j, y + 50), radius=10, fill=(20, 20, 30, 255))
    d.rounded_rectangle((x - 22 + j, y - 42, x + 22 + j, y + 38), radius=6, fill=(120, 220, 140, 255) if buzz else (60, 70, 90, 255))
    if buzz:
        for k in (1, 2):
            d.arc((x - 40 - 18 * k, y - 40 - 18 * k, x + 40 + 18 * k, y + 40 + 18 * k), -40, 40, fill=(255, 255, 255, 220), width=5)
            d.arc((x - 40 - 18 * k, y - 40 - 18 * k, x + 40 + 18 * k, y + 40 + 18 * k), 140, 220, fill=(255, 255, 255, 220), width=5)


# ---------------------------------------------------------------- scenes ---
def draw_intro(i, lt, d, fx, f_small):
    cx, hip = HW / 2, FLOOR - 300
    L = INTRO
    if i == 0:  # phone rings -> panic -> hides under blanket
        if lt < 2.2:
            person(d, cx - 30, hip, dict(STAND, aR=(150, 170)), L, "panic", t=lt)
            phone(d, cx + 170, FLOOR - 40, 1, lt)
            bubble(fx, cx, 640, "who calls people?!", f_small)
        else:
            k = ease_out(min(1, (lt - 2.2) / 0.4))
            d.ellipse((cx - 230, FLOOR - 260 * k - 20, cx + 230, FLOOR + 30), fill=(90, 140, 220, 255))
            d.ellipse((cx - 30, FLOOR - 260 * k + 30, cx + 30, FLOOR - 260 * k + 60), fill=(255, 255, 255, 200))
            phone(d, cx + 200, FLOOR - 40, 1 if lt < 4.6 else 0, lt)
            if lt > 2.8:
                bubble(fx, cx, 900, "*pretends to be asleep*", f_small)
    elif i == 1:  # party: corner, cup, checks watch
        d.rectangle((0, 0, 40, FLOOR), fill=(15, 20, 40, 255))
        look_watch = int(lt / 1.2) % 2 == 1
        pose = dict(STAND, aL=(150, 120) if look_watch else (-10, 40), aR=(30, 150))
        p = person(d, 140, hip, pose, L, "meh", t=lt)
        hx, hy = p["hR"]
        d.polygon([(hx - 22, hy - 50), (hx + 22, hy - 50), (hx + 16, hy + 10), (hx - 16, hy + 10)], fill=(220, 40, 60, 255))
        sweat = (lt * 0.8) % 1
        hx2, hy2 = p["head"]
        fx.ellipse((hx2 + 50, hy2 - 30 + sweat * 50, hx2 + 70, hy2 - 5 + sweat * 50), fill=(140, 200, 255, 230))
        bubble(fx, 330, 640, "can we leave yet?", f_small)
    elif i == 2:  # plans cancelled -> celebrates
        if lt < 1.0:
            person(d, cx, hip, STAND, L, "neutral", t=lt)
            phone(d, cx + 150, hip - 120, 1, lt)
        else:
            jump = abs(math.sin((lt - 1) * 6)) * 90
            pose = dict(STAND, aL=(-160, -175), aR=(160, 175), lL=(-25, 10), lR=(25, -10))
            person(d, cx, hip - jump, pose, L, "happy", t=lt)
            rng = np.random.default_rng(int(lt * 10))
            for _ in range(40):
                x, y = rng.uniform(0, HW), rng.uniform(300, FLOOR)
                fx.rectangle((x, y, x + 14, y + 8), fill=tuple(int(c) for c in rng.choice(
                    [(255, 220, 90), (255, 90, 140), (90, 220, 255), (140, 255, 140)])) + (255,))
            bubble(fx, cx, 640, "BEST. DAY. EVER.", f_small)
    else:  # weekend: sofa, cat, book, tea
        d.rounded_rectangle((40, FLOOR - 260, HW - 40, FLOOR - 40), radius=40, fill=(110, 60, 70, 255))
        d.rounded_rectangle((40, FLOOR - 360, HW - 40, FLOOR - 230), radius=40, fill=(130, 70, 80, 255))
        pose = {"lean": -8, "lL": (80, 10), "lR": (75, 5), "aL": (40, 140), "aR": (-30, 150)}
        p = person(d, cx - 40, FLOOR - 250, pose, L, "happy", t=lt)
        bx, by = p["hR"]
        d.polygon([(bx - 60, by - 40), (bx + 10, by - 50), (bx + 10, by + 20), (bx - 60, by + 30)], fill=(240, 240, 230, 255))
        cxx = cx + 140
        d.ellipse((cxx - 60, FLOOR - 330, cxx + 60, FLOOR - 250), fill=(240, 150, 60, 255))     # cat
        d.ellipse((cxx + 30, FLOOR - 360, cxx + 90, FLOOR - 300), fill=(240, 150, 60, 255))
        d.polygon([(cxx + 38, FLOOR - 348), (cxx + 48, FLOOR - 380), (cxx + 60, FLOOR - 352)], fill=(240, 150, 60, 255))
        d.polygon([(cxx + 64, FLOOR - 352), (cxx + 78, FLOOR - 382), (cxx + 86, FLOOR - 346)], fill=(240, 150, 60, 255))
        for k in range(2):  # zzz
            s = (lt * 0.5 + k * 0.5) % 1
            fx.text((cxx + 90 + s * 40, FLOOR - 400 - s * 80), "z", font=font(FONT_BLACK, 40 + int(20 * s)),
                    fill=(255, 255, 255, int(255 * (1 - s))), anchor="mm")
        bubble(fx, cx, 640, "perfect. no humans.", f_small)


def draw_extro(i, lt, d, fx, f_small):
    cx, hip = HW / 2, FLOOR - 300
    L = EXTRO
    if i == 0:  # answers instantly
        wave_ = 30 * math.sin(lt * 8)
        p = person(d, cx, hip, dict(STAND, aR=(150 + wave_ * 0.3, 175), aL=(-150 + wave_, -170 + wave_)), L, "happy", t=lt)
        hx, hy = p["hR"]
        phone(d, hx + 10, hy - 20, 0, lt)
        bubble(fx, cx, 640, "HEYYY! TELL ME ALL", f_small)
    elif i == 1:  # dancing on a table, disco lights
        for k in range(4):
            a = lt * 2 + k * 1.6
            col = [(255, 80, 160, 70), (80, 200, 255, 70), (255, 230, 80, 70), (140, 255, 120, 70)][k]
            fx.polygon([(HW / 2, 260), (HW / 2 + 500 * math.sin(a) - 80, FLOOR), (HW / 2 + 500 * math.sin(a) + 80, FLOOR)], fill=col)
        fx.ellipse((HW / 2 - 40, 220, HW / 2 + 40, 300), fill=(220, 220, 240, 255))
        d.rectangle((60, FLOOR - 130, HW - 60, FLOOR - 100), fill=(80, 50, 40, 255))
        d.rectangle((90, FLOOR - 100, 110, FLOOR), fill=(80, 50, 40, 255))
        d.rectangle((HW - 110, FLOOR - 100, HW - 90, FLOOR), fill=(80, 50, 40, 255))
        b = math.sin(lt * 9)
        pose = {"lean": 10 * b, "lL": (-20 + 25 * b, 10), "lR": (20 + 25 * b, -10),
                "aL": (-150 + 30 * b, -120), "aR": (150 + 30 * b, 120)}
        person(d, cx, FLOOR - 130 - 300 - 4 * abs(b), pose, L, "happy", t=lt)
        bubble(fx, cx, 560, "WHO WANTS KARAOKE?!", f_small)
    elif i == 2:  # sad under a rain cloud
        person(d, cx, hip, dict(STAND, lean=12, aL=(-5, 5), aR=(5, -5)), L, "sad", t=lt)
        fx.ellipse((cx - 150, 640, cx + 30, 760), fill=(110, 110, 130, 255))
        fx.ellipse((cx - 60, 600, cx + 150, 760), fill=(120, 120, 140, 255))
        for k in range(14):
            s = (lt * 1.5 + k / 14) % 1
            x = cx - 130 + (k * 37) % 260
            y = 760 + s * 420
            fx.line((x, y, x - 6, y + 30), fill=(150, 200, 255, 220), width=5)
        bubble(fx, cx, 545, "but... why?", f_small)
    else:  # weekend: out the door, 5 plans
        k = min(1, lt / 1.8)
        x = cx - 120 + 320 * ease_out(k)
        d.rectangle((HW - 150, FLOOR - 470, HW - 20, FLOOR), fill=(90, 50, 30, 255))
        d.ellipse((HW - 135, FLOOR - 250, HW - 115, FLOOR - 230), fill=(255, 210, 90, 255))
        person(d, x, hip, {"lean": 10, "lL": (30 * math.sin(lt * 10), 0), "lR": (-30 * math.sin(lt * 10), 0),
                           "aL": (-150, -170), "aR": (60, 30)}, L, "happy", t=lt)
        plans = ["9am brunch", "11am gym class", "2pm birthday", "6pm concert", "11pm afterparty"]
        for j, pl in enumerate(plans):
            a = min(1, max(0, (lt - 0.3 - j * 0.35) / 0.2))
            if a > 0:
                fx.rounded_rectangle((30, 640 + j * 80, 330, 700 + j * 80), radius=14, fill=(255, 255, 255, int(235 * a)))
                fx.text((48, 670 + j * 80), pl, font=f_small, fill=(20, 20, 20, int(255 * a)),
                        anchor="lm")


def render_audio(path):
    make_audio(path, TOTAL, [sc_start(i) for i in range(NS)], 4)
    with wave.open(path) as w:
        mix = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32767 * 0.5
    n = len(mix)
    rng = np.random.default_rng(3)

    def put(sig, at, g=1.0):
        s = int(at * SR)
        e = min(n, s + len(sig))
        if 0 <= s < n:
            mix[s:e] += sig[:e - s] * g

    def tt(dur):
        return np.arange(int(dur * SR)) / SR

    s0 = sc_start(0)
    for k in range(4):  # phone buzz
        x = tt(0.35)
        put(np.sign(np.sin(2 * np.pi * 180 * x)) * 0.5 * (np.sin(2 * np.pi * 25 * x) > 0), s0 + 0.3 + k * 0.6, 0.12)
    s2 = sc_start(2)
    x = tt(1.0)
    put(sum(np.sin(2 * np.pi * f * x) for f in (523, 659, 784, 1046)) * np.exp(-x * 3), s2 + 1.0, 0.1)  # yay chord
    nz = rng.standard_normal(int(4.4 * SR))
    put((nz - np.convolve(nz, np.ones(5) / 5, "same")) * 0.05, s2 + 1.0)  # rain
    s3 = sc_start(3)
    x = tt(0.3)
    put(np.sin(2 * np.pi * np.cumsum(90 + 60 * np.exp(-x * 20)) / SR) * np.exp(-x * 12), s3 + 1.9, 0.6)  # door slam
    mix = np.tanh(mix * 1.15) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "output", "11-introvert-vs-extrovert.mp4")
    wav = out + ".wav"
    render_audio(wav)
    bgL, bgR = side_bg(*INTRO["bg"]), side_bg(*EXTRO["bg"])
    f_small = font(FONT_BOLD, 34)
    tagL = pill("INTROVERT", font(FONT_BLACK, 46), (255, 255, 255), (70, 110, 200, 255))
    tagR = pill("EXTROVERT", font(FONT_BLACK, 46), (255, 255, 255), (255, 130, 40, 255))
    caps = [pill(c, font(FONT_BLACK, 54), (20, 20, 20), (255, 255, 255, 245)) for c in SCENES]
    hook = text_block("INTROVERT vs EXTROVERT", 112, (255, 255, 255), W - 140, stroke=5)
    hook_sub = pill("which one are you?", font(FONT_BOLD, 50), (20, 20, 20), (255, 220, 90, 255))
    end1 = text_block("Which one are you?", 104, (255, 255, 255), W - 140, stroke=5)
    end2 = pill("Comment  I  or  E", font(FONT_BLACK, 56), (20, 20, 20), (255, 220, 90, 255))
    arrow = emoji_img("👇", 150)
    dim = Image.new("RGBA", (W, H), (0, 0, 0, 130))

    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out,
    ], stdin=subprocess.PIPE)
    for fi in range(int(TOTAL * FPS)):
        t = fi / FPS
        frame = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        if HOOK <= t < HOOK + NS * SCENE:
            i = int((t - HOOK) // SCENE)
            lt = t - sc_start(i)
        else:
            i, lt = (0, 0.0) if t < HOOK else (2, 3.0)
        for side, (bg, fn) in enumerate(((bgL, draw_intro), (bgR, draw_extro))):
            half = bg.copy()
            lay = Image.new("RGBA", (HW, H), (0, 0, 0, 0))
            fxl = Image.new("RGBA", (HW, H), (0, 0, 0, 0))
            fn(i, lt, ImageDraw.Draw(lay), ImageDraw.Draw(fxl), f_small)
            half.alpha_composite(lay)
            half.alpha_composite(fxl)
            frame.alpha_composite(half, (side * HW, 0))
        d = ImageDraw.Draw(frame)
        d.rectangle((HW - 4, 0, HW + 4, H), fill=(255, 255, 255, 255))
        paste_center(frame, tagL, HW / 2, 420, 1, 1)
        paste_center(frame, tagR, HW + HW / 2, 420, 1, 1)
        if t < HOOK:
            frame.alpha_composite(dim)
            paste_center(frame, hook, W / 2, 800, 0.7 + 0.3 * ease_back(t / 0.5), min(1, t / 0.2))
            paste_center(frame, hook_sub, W / 2, 800 + hook.height / 2 + 70, ease_back((t - 0.5) / 0.4), 1)
        elif t < HOOK + NS * SCENE:
            paste_center(frame, caps[i], W / 2, 300, 0.7 + 0.3 * ease_back(lt / 0.35), min(1, lt / 0.15))
        else:
            lt2 = t - (HOOK + NS * SCENE)
            frame.alpha_composite(dim)
            paste_center(frame, end1, W / 2, 760, 0.7 + 0.3 * ease_back(lt2 / 0.5), min(1, lt2 / 0.2))
            paste_center(frame, end2, W / 2, 760 + end1.height / 2 + 80, ease_back((lt2 - 0.4) / 0.4), 1)
            paste_center(frame, arrow, W / 2, 1120 + 20 * math.sin(lt2 * 6), ease_out((lt2 - 0.7) / 0.3), 1)
        d.rounded_rectangle((60, 120, W - 60, 132), radius=6, fill=(255, 255, 255, 80))
        d.rounded_rectangle((60, 120, 60 + (W - 120) * t / TOTAL, 132), radius=6, fill=(255, 220, 90, 255))
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    with open(os.path.splitext(out)[0] + ".txt", "w") as f:
        f.write("Introvert vs Extrovert 😂 Which one are you? Comment I or E 👇\n\n"
                "#introvert #extrovert #relatable #funny #animation #comedy #shorts\n")
    print(f"✓ {out} ({TOTAL:.1f}s)")


if __name__ == "__main__":
    main()
