#!/usr/bin/env python3
"""Narrated animated football story: "The Miracle of Istanbul" (2005 Champions League
final). Generic animated players (no real likenesses), real match facts in the narration.

Usage: python3 football_story.py [output.mp4]
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate import FONT_BLACK, FONT_BOLD, emoji_img, ease_back, ease_out, font, paste_center, pill, text_block  # noqa: E402
from intro_extro import person  # noqa: E402

W, H, FPS, SR = 1080, 1920, 30, 44100
HERE = os.path.dirname(os.path.abspath(__file__))
VO_DIR = os.path.join(HERE, "assets", "istanbul")
LINES = [
    "Half-time in the 2005 Champions League final. AC Milan three, Liverpool nil.",
    "Milan scored in the very first minute. Then twice more before the break.",
    "Liverpool's players were heartbroken. The final looked over.",
    "But in the stands, their fans began to sing. You'll Never Walk Alone.",
    "Fifty-four minutes. Steven Gerrard heads one in. Three, one.",
    "Two minutes later, Vladimir Smicer scores from distance. Three, two.",
    "Then a penalty. Xabi Alonso's shot is saved... but he smashes in the rebound.",
    "Three goals in six minutes. Three, three.",
    "In extra time, Shevchenko has two chances from point-blank range. Jerzy Dudek saves both.",
    "Penalties. Milan miss one. Dudek saves another. Then Shevchenko steps up.",
    "Saved. Liverpool are champions of Europe.",
    "They still call it... the Miracle of Istanbul.",
]
VO_DUR = [6.687, 5.068, 4.519, 5.068, 5.146, 5.486, 6.191, 3.866, 7.001, 6.348, 3.396, 3.474]
KEYS = ["ht", "milan", "sad", "fans", "gerrard", "smicer", "alonso", "level", "dudek", "pens", "saved", "title"]
GAP = [0.3, 0.4, 0.5, 0.8, 1.0, 1.0, 1.0, 0.9, 0.6, 1.4, 1.6, 4.0]
LEAD = 0.15
BEATS, _t = [], 0.0
for _k in range(len(LINES)):
    BEATS.append(_t)
    _t += LEAD + VO_DUR[_k] + GAP[_k]
TOTAL = _t

GROUND = 1660
S = 0.55
HIPY = GROUND - int(375 * S)
GOAL_X, BAR_Y = 935, GROUND - 480
LFC = {"shirt": (200, 16, 36), "pants": (170, 10, 28), "hair": (40, 30, 25)}
ACM = {"shirt": (245, 245, 245), "pants": (225, 225, 230), "hair": (30, 25, 20)}
GK_L = {"shirt": (235, 210, 40), "pants": (60, 60, 60), "hair": (50, 40, 30)}
GK_M = {"shirt": (30, 50, 120), "pants": (20, 30, 70), "hair": (20, 20, 20)}
STAND = {"lean": 0, "lL": (-5, -2), "lR": (5, 2), "aL": (-14, -6), "aR": (14, 6)}


def beat_at(t):
    i = max(k for k, b in enumerate(BEATS) if b <= t)
    return i, t - BEATS[i]


def lerp(a, b, k):
    return a + (b - a) * k


# ------------------------------------------------------------- scenery -----
def stadium():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    a = np.linspace(0, 1, 620)[:, None, None]
    sky = np.array([5, 8, 25.0]) * (1 - a) + np.array([20, 25, 55.0]) * a
    img.paste(Image.fromarray(np.repeat(sky, W, axis=1).astype(np.uint8)), (0, 0))
    d = ImageDraw.Draw(img)
    # stands
    d.polygon([(0, 560), (W, 520), (W, 1010), (0, 1010)], fill=(25, 22, 35, 255))
    d.rectangle((0, 990, W, 1020), fill=(40, 40, 55, 255))
    # floodlight towers
    for x in (90, 990):
        d.rectangle((x - 6, 240, x + 6, 560), fill=(50, 50, 60, 255))
        d.rectangle((x - 50, 220, x + 50, 260), fill=(230, 235, 255, 255))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for x in (90, 990):
        gd.ellipse((x - 200, 100, x + 200, 400), fill=(220, 230, 255, 70))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(60)))
    # pitch with mowing stripes
    for k in range(10):
        y0 = 1020 + (H - 1020) * (k / 10) ** 1.2
        y1 = 1020 + (H - 1020) * ((k + 1) / 10) ** 1.2
        d.rectangle((0, y0, W, y1), fill=(34, 120, 50, 255) if k % 2 else (40, 135, 58, 255))
    d.line((0, 1060, W, 1060), fill=(235, 240, 235, 255), width=5)
    d.line((0, 1820, W, 1820), fill=(235, 240, 235, 255), width=7)
    d.line((600, 1060, 520, 1820), fill=(235, 240, 235, 160), width=5)  # box line
    return img


def crowd_layer(seed=1):
    img = Image.new("RGBA", (W, 480), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    for row in range(12):
        y = 40 + row * 36
        for x in range(-10, W + 10, 26):
            xx = x + (row % 2) * 13 + rng.uniform(-4, 4)
            r = rng.random()
            col = (210, 25, 40) if r < 0.62 else ((240, 240, 240) if r < 0.82 else (70, 60, 80))
            d.ellipse((xx - 11, y - 11, xx + 11, y + 11), fill=col + (255,))
            d.rectangle((xx - 12, y + 8, xx + 12, y + 30), fill=tuple(int(c * 0.6) for c in col) + (255,))
    return img


def goal(d, ripple=0.0, t=0.0):
    post = (245, 245, 245, 255)
    d.line((GOAL_X, BAR_Y, GOAL_X, GROUND), fill=post, width=14)
    d.line((GOAL_X, BAR_Y, W + 20, BAR_Y - 30), fill=post, width=12)
    for k in range(9):  # net
        x = GOAL_X + 20 + k * 18
        bulge = ripple * 40 * math.sin(k / 8 * math.pi) * math.sin(t * 30)
        d.line((x + bulge, BAR_Y - 2 * k, x + bulge + 10, GROUND), fill=(255, 255, 255, 120), width=2)
    for k in range(1, 12):
        y = BAR_Y + k * (GROUND - BAR_Y) / 12
        d.line((GOAL_X + 8, y, W, y - 10), fill=(255, 255, 255, 90), width=2)


def ball(d, x, y, spin=0.0, r=17):
    d.ellipse((x - r, y - r, x + r, y + r), fill=(250, 250, 250, 255), outline=(40, 40, 40, 255), width=2)
    for k in range(3):
        a = spin + k * 2.09
        px, py = x + r * 0.5 * math.cos(a), y + r * 0.5 * math.sin(a)
        d.ellipse((px - 4, py - 4, px + 4, py + 4), fill=(30, 30, 30, 255))


def arc(p0, p1, k, height):
    return (lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k) - height * 4 * k * (1 - k))


def kicker(d, x, lt, kick_t, look, mood="neutral", run=0.9, header=False):
    """Runs up to the ball and strikes at kick_t. Returns foot/head position."""
    if lt < kick_t - run:
        p = person(d, x - 160, HIPY, STAND, look, mood, s=S, t=lt)
    elif lt < kick_t:
        k = (lt - (kick_t - run)) / run
        ph = k * 8
        s = math.sin(ph)
        pose = {"lean": 8, "lL": (28 * s, 20 * s), "lR": (-28 * s, -20 * s), "aL": (-30 * s, -10), "aR": (30 * s, 10)}
        jump = 120 * ease_out(k) if header and k > 0.6 else 0
        p = person(d, lerp(x - 160, x, k), HIPY - abs(s) * 8 - jump, pose, look, mood, s=S, t=lt)
    else:
        k = min(1, (lt - kick_t) / 0.25)
        if header:
            fall = max(0, 1 - (lt - kick_t) / 0.5)
            p = person(d, x + 20, HIPY - 120 * fall, dict(STAND, lean=-15, aL=(-150, -160), aR=(150, 160)), look,
                       "happy" if lt > kick_t + 0.5 else mood, s=S, t=lt)
        else:
            pose = dict(STAND, lean=-12 * k, lL=(-8, 0), lR=(lerp(-20, 95, k), lerp(-30, 100, k)), aL=(-60, -70), aR=(40, 30))
            p = person(d, x, HIPY, pose, look, mood, s=S, t=lt)
    return p


def keeper(d, lt, look, dive_t=None, dive_dir=-1, mood="neutral", wobble=False):
    """Keeper on the line. dive_dir -1 = up (toward the top corner), +1 = low."""
    x = GOAL_X - 70
    if dive_t is None or lt < dive_t:
        if wobble:  # jelly legs on the line
            w = math.sin(lt * 9)
            pose = {"lean": 6 * w, "lL": (-25 + 25 * w, 20 * w), "lR": (25 + 25 * w, -20 * w), "aL": (-110 + 30 * w, -90), "aR": (110 - 30 * w, 90)}
        else:
            pose = dict(STAND, lL=(-18, -6), lR=(18, 6), aL=(-60, -40), aR=(60, 40))
        return person(d, x, HIPY + 10, pose, look, mood, s=S, t=lt)
    k = ease_out(min(1, (lt - dive_t) / 0.35))
    if dive_dir < 0:  # spring up toward the top corner, arms high
        rot = lerp(0, -18, k)
        y = HIPY + 10 - 170 * math.sin(min(1, (lt - dive_t) / 0.7) * math.pi * 0.5 + (0 if lt - dive_t < 0.7 else 0))
        pose = dict(STAND, aL=(-170, -178), aR=(170, 178), lL=(-10, 20), lR=(15, 30))
    else:  # drop low across the line, arms reaching down the post
        rot = lerp(0, 30, k)
        y = lerp(HIPY + 10, HIPY + 70, k)
        pose = dict(STAND, aL=(-60, -40), aR=(60, 40), lL=(-35, -10), lR=(35, 10))
    return person(d, x + 15 * k, y, pose, look, mood, s=S, rot=rot, t=lt)


def scoreboard(milan, lfc, clock, pens=None):
    img = Image.new("RGBA", (860, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, 859, 119), radius=24, fill=(12, 12, 20, 235))
    d.rounded_rectangle((14, 14, 330, 105), radius=16, fill=(245, 245, 245, 255))
    d.rounded_rectangle((530, 14, 845, 105), radius=16, fill=(200, 16, 36, 255))
    f = font(FONT_BLACK, 50)
    d.text((172, 60), "MILAN", font=f, fill=(20, 20, 20, 255), anchor="mm")
    d.text((688, 60), "LIVERPOOL", font=font(FONT_BLACK, 46), fill=(255, 255, 255, 255), anchor="mm")
    d.text((430, 50), f"{milan} - {lfc}", font=font(FONT_BLACK, 64), fill=(255, 255, 255, 255), anchor="mm")
    d.text((430, 100), clock, font=font(FONT_BLACK, 30), fill=(255, 220, 90, 255), anchor="mm")
    if pens:
        d.text((430, 98), pens, font=font(FONT_BOLD, 24), fill=(255, 220, 90, 255), anchor="mm")
    return img


# ----------------------------------------------------------------- audio ---
def render_audio(path, events):
    n = int(TOTAL * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(4)
    mix = np.zeros(n)

    def put(sig, at, g=1.0):
        s = int(at * SR)
        e = min(n, s + len(sig))
        if 0 <= s < n:
            mix[s:e] += sig[:e - s] * g

    def tt(dur):
        return np.arange(int(dur * SR)) / SR

    def lp_noise(m, k):
        x = rng.standard_normal(m)
        return np.convolve(x, np.ones(k) / k, "same")

    # crowd bed
    bed = lp_noise(n, 30) * 1.8
    mix += bed * (0.10 + 0.05 * np.sin(t * 0.7))

    def roar(at, dur=3.0, g=0.6):
        x = tt(dur)
        env = np.minimum(1, x / 0.15) * np.exp(-np.maximum(0, x - 0.6) * 1.3)
        put(lp_noise(len(x), 12) * 4 * env, at, g)

    def groan(at, g=0.3):
        x = tt(1.6)
        put(lp_noise(len(x), 60) * 6 * np.sin(np.pi * x / 1.6), at, g)

    def whistle(at, dur=0.5, g=0.22):
        x = tt(dur)
        put(np.sin(2 * np.pi * 2900 * x) * (0.6 + 0.4 * np.sin(2 * np.pi * 32 * x)) * np.minimum(1, (dur - x) / 0.03), at, g)

    def thump(at, g=0.5):
        x = tt(0.2)
        put(np.sin(2 * np.pi * np.cumsum(70 + 150 * np.exp(-x * 30)) / SR) * np.exp(-x * 18), at, g)

    for kind, at in events:
        if kind == "kick":
            thump(at)
        elif kind == "goal_l":
            roar(at, 3.4, 0.75)
        elif kind == "goal_m":
            roar(at, 2.0, 0.35)
            groan(at + 0.3, 0.12)
        elif kind == "save":
            thump(at, 0.35)
            roar(at, 1.6, 0.45)
        elif kind == "miss":
            groan(at, 0.25)
            roar(at + 0.2, 1.8, 0.4)
        elif kind == "whistle":
            whistle(at)
        elif kind == "whistle3":
            for k in range(3):
                whistle(at + k * 0.45, 0.35 if k < 2 else 0.8)
        elif kind == "sing":  # crowd "oooh" chorus swell (no melody)
            x = tt(6.0)
            env = np.minimum(1, x / 1.5) * np.minimum(1, (6 - x) / 1.0)
            ch = sum(np.sin(2 * np.pi * f * x * (1 + 0.003 * np.sin(x * 5 + f))) for f in (196, 247, 294, 392, 494))
            put((ch * 0.5 + lp_noise(len(x), 20) * 3) * env, at, 0.06)
        elif kind == "heart":
            for k in range(5):
                for off, g in ((0, 0.5), (0.16, 0.35)):
                    x = tt(0.15)
                    put(np.sin(2 * np.pi * 50 * x) * np.exp(-x * 25), at + k * 0.6 + off, g)

    # score: sad minor pad -> building strings -> triumphant major
    def chord(at, dur, notes, g):
        x = tt(dur)
        env = np.minimum(1, x / 0.6) * np.minimum(1, (dur - x) / 0.6)
        sig = sum(np.sin(2 * np.pi * 440 * 2 ** ((m - 69) / 12) * x) + 0.3 * np.sin(4 * np.pi * 440 * 2 ** ((m - 69) / 12) * x * 1.002)
                  for m in notes)
        put(sig * env, at, g)

    sad = [(45, 52, 57, 60), (41, 48, 57, 60), (43, 50, 55, 59), (40, 47, 55, 59)]
    k4 = BEATS[4]
    for j in range(int(k4 / 3.2) + 1):
        chord(j * 3.2, 3.6, sad[j % 4], 0.035)
    build = [(45, 52, 57, 64), (41, 53, 57, 65), (48, 55, 60, 67), (43, 55, 59, 67)]
    tB = k4
    j = 0
    while tB < BEATS[10]:
        chord(tB, 2.9, build[j % 4], 0.03 + 0.012 * min(1, (tB - k4) / 25))
        tB += 2.6
        j += 1
    tri = [(48, 55, 60, 64, 72), (41, 53, 57, 65, 69), (43, 55, 59, 62, 67), (48, 55, 60, 64, 72)]
    for j in range(4):
        chord(BEATS[10] + j * 2.4, 2.8, tri[j], 0.05)
    x = tt(2.0)
    put(np.sin(2 * np.pi * 65 * x) * np.exp(-x * 2) * 0.5, BEATS[10] + LEAD)  # boom on "Saved"

    voice = np.zeros(n)
    for k, st in enumerate(BEATS):
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(VO_DIR, f"line{k}.mp3"),
                              "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
        v = np.frombuffer(raw, np.int16).astype(np.float64) / 32768
        s = int((st + LEAD) * SR)
        e = min(n, s + len(v))
        voice[s:e] += v[:e - s]
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, "same")
    env = np.clip(env / (env.max() + 1e-9) * 3, 0, 1)
    mix = np.tanh(mix * 1.2) * 0.8 * (1 - 0.55 * env) + voice * 1.15
    fade = np.clip((TOTAL - t) / 1.5, 0, 1)
    mix = np.clip(mix, -1, 1) * fade
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


# --------------------------------------------------------------- scenes ----
def T(k, x):  # absolute time of an event at offset x inside beat k
    return BEATS[k] + x


def shot_events():
    ev = [("whistle", T(1, 0.2))]
    for x in (0.9, 2.3, 3.7):
        ev += [("kick", T(1, x)), ("goal_m", T(1, x + 0.45))]
    ev += [("whistle", T(3, 0.3)), ("sing", T(3, 0.4))]
    ev += [("kick", T(4, 2.5)), ("goal_l", T(4, 2.95))]
    ev += [("kick", T(5, 2.4)), ("goal_l", T(5, 3.15))]
    ev += [("kick", T(6, 1.3)), ("save", T(6, 1.75)), ("kick", T(6, 3.6)), ("goal_l", T(6, 3.95))]
    ev += [("goal_l", T(7, 0.2))]
    ev += [("kick", T(8, 2.4)), ("save", T(8, 2.8)), ("kick", T(8, 3.5)), ("save", T(8, 3.9))]
    ev += [("kick", T(9, 1.3)), ("miss", T(9, 1.7)), ("kick", T(9, 2.8)), ("save", T(9, 3.2)), ("heart", T(9, 4.6))]
    ev += [("kick", T(10, 0.05)), ("save", T(10, 0.4)), ("goal_l", T(10, 0.6)), ("whistle3", T(10, 0.9))]
    return ev


def draw_scene(i, lt, d, fx, st):
    """Returns (scoreboard tuple, big text key or None, celebrate flag, ripple)."""
    big, celeb, rip = None, False, 0.0
    if i == 0:
        score = (3, 0, "HALF-TIME")
        for k, x in enumerate((640, 760)):
            person(d, x, HIPY - 60 * abs(math.sin(lt * 4 + k)), dict(STAND, aL=(-150, -170), aR=(150, 170)), ACM, "happy", s=S * 0.8, t=lt)
        person(d, 330, HIPY + 120, {"lean": 40, "lL": (80, -80), "lR": (70, -90), "aL": (60, 140), "aR": (40, 150)}, LFC, "sad", s=S, t=lt)
    elif i == 1:
        n_goals = sum(lt > x + 0.45 for x in (0.9, 2.3, 3.7))
        score = (n_goals, 0, ["1'", "1'", "39'", "44'"][n_goals])
        goal(d, st["rip"], lt)
        cur = [x for x in (0.9, 2.3, 3.7) if lt > x - 0.9][-1] if lt > 0 else 0.9
        k_dive = cur + 0.25
        keeper(d, lt, GK_L, dive_t=k_dive, dive_dir=1 if cur == 2.3 else -1, mood="sad" if lt > cur + 0.5 else "panic")
        kicker(d, 600, lt - (cur - 0.9), 0.9, ACM, "neutral")
        bk = (lt - cur) / 0.45
        if 0 <= bk <= 1:
            bx, by = arc((640, GROUND - 20), (GOAL_X + 60, GROUND - 250 if cur != 2.3 else GROUND - 60), bk, 120)
            ball(fx, bx, by, lt * 20)
        elif bk > 1:
            ball(fx, GOAL_X + 70, GROUND - 25)
            rip = max(0, 1 - (bk - 1))
        elif lt < cur:
            ball(fx, 640, GROUND - 20)
    elif i == 2:
        score = (3, 0, "HALF-TIME")
        person(d, 420, HIPY + 120, {"lean": 40, "lL": (80, -80), "lR": (70, -90), "aL": (60, 140), "aR": (40, 150)}, LFC, "sad", s=S, t=lt)
        person(d, 640, HIPY, dict(STAND, lean=15, aL=(10, 30), aR=(-10, -30)), LFC, "sad", s=S, t=lt)
    elif i == 3:
        score = (3, 0, "SECOND HALF")
        celeb = True
        person(d, 540, HIPY, dict(STAND, aL=(-150, -170), aR=(20, 10)), LFC, "neutral", s=S, t=lt)
    elif i in (4, 5, 6):
        kick_t = {4: 2.5, 5: 2.4, 6: 1.3}[i]
        goal_t = {4: 2.95, 5: 3.15, 6: 3.95}[i]
        score = (3, (i - 3) if lt > goal_t else (i - 4), {4: "54'", 5: "56'", 6: "60'"}[i])
        goal(d, st["rip"], lt)
        if i == 4:  # header from a cross
            keeper(d, lt, GK_M, dive_t=kick_t + 0.15, dive_dir=1, mood="panic")
            kicker(d, 720, lt, kick_t, LFC, "neutral", header=True)
            if lt < kick_t:
                k = min(1, max(0, (lt - (kick_t - 1.2)) / 1.2))
                bx, by = arc((60, GROUND - 300), (760, GROUND - 420), k, 300)
                if lt > kick_t - 1.2:
                    ball(fx, bx, by, lt * 15)
            else:
                k = min(1, (lt - kick_t) / 0.45)
                bx, by = arc((760, GROUND - 420), (GOAL_X + 60, GROUND - 120), k, 30)
                ball(fx, bx, by, lt * 20)
        elif i == 5:  # long-range shot
            keeper(d, lt, GK_M, dive_t=kick_t + 0.45, dive_dir=1, mood="panic")
            kicker(d, 260, lt, kick_t, LFC, "neutral")
            k = (lt - kick_t) / 0.75
            if k < 0:
                ball(fx, 300, GROUND - 20)
            else:
                bx, by = arc((300, GROUND - 20), (GOAL_X + 60, GROUND - 60), min(1, k), 160)
                ball(fx, bx, by, lt * 20)
        else:  # penalty saved, rebound scored
            save_t = kick_t + 0.45
            keeper(d, lt, GK_M, dive_t=kick_t + 0.1, dive_dir=1, mood="panic")
            if lt < 3.3:
                kicker(d, 500, lt, kick_t, LFC, "neutral")
            else:
                kicker(d, 700, lt - 2.3, 1.3, LFC, "neutral", run=0.4)
            if lt < kick_t:
                ball(fx, 540, GROUND - 20)
            elif lt < save_t:
                bx, by = arc((540, GROUND - 20), (GOAL_X - 60, GROUND - 60), (lt - kick_t) / 0.45, 40)
                ball(fx, bx, by, lt * 20)
            elif lt < 3.6:
                k = min(1, (lt - save_t) / 0.6)
                bx, by = arc((GOAL_X - 60, GROUND - 60), (740, GROUND - 20), k, 120)
                ball(fx, bx, by, lt * 20)
                if lt < save_t + 0.8:
                    big = "saved"
            else:
                k = min(1, (lt - 3.6) / 0.35)
                bx, by = arc((740, GROUND - 20), (GOAL_X + 70, GROUND - 160), k, 30)
                ball(fx, bx, by, lt * 20)
        if lt > goal_t:
            big, celeb = "goal", True
            rip = max(0, 1 - (lt - goal_t))
    elif i == 7:
        score = (3, 3, "60'")
        celeb = True
        for k, x in enumerate((300, 540, 780)):
            j = abs(math.sin(lt * 5 + k * 1.3)) * 70
            person(d, x, HIPY - j, dict(STAND, aL=(-150, -170), aR=(150, 170), lL=(-25, 10), lR=(25, -10)), LFC, "happy", s=S, t=lt)
        big = "33"
    elif i == 8:
        score = (3, 3, "117'")
        goal(d, 0, lt)
        first, second = 2.4, 3.5
        cur = first if lt < second - 0.3 else second
        keeper(d, lt, GK_L, dive_t=cur + 0.1, dive_dir=-1 if cur == first else 1, mood="neutral")
        kicker(d, 560, lt - (cur - 2.4), 2.4, ACM, "neutral", run=0.6)
        k = (lt - cur) / 0.4
        if k < 0:
            ball(fx, 600, GROUND - 20)
        elif k <= 1:
            bx, by = arc((600, GROUND - 20), (GOAL_X - 70, GROUND - (300 if cur == first else 90)), k, 40)
            ball(fx, bx, by, lt * 20)
        else:
            bx, by = arc((GOAL_X - 70, GROUND - 200), (500, BAR_Y - 200), min(1, (k - 1) / 1.5), 200)
            ball(fx, bx, by, lt * 20)
            big = "saved"
    elif i == 9:
        score = (3, 3, "PENALTIES")
        goal(d, 0, lt)
        keeper(d, lt, GK_L, wobble=True, mood="neutral", dive_t=2.95 if 2.7 < lt < 4.2 else None, dive_dir=-1)
        if lt < 2.3:
            kicker(d, 500, lt, 1.3, ACM, "neutral")
            k = (lt - 1.3) / 0.5
            if k < 0:
                ball(fx, 540, GROUND - 20)
            else:
                bx, by = arc((540, GROUND - 20), (W + 60, BAR_Y - 260), min(1, k), 60)  # over the bar
                ball(fx, bx, by, lt * 20)
                if k > 0.6:
                    big = "miss"
        elif lt < 4.2:
            kicker(d, 500, lt - 1.5, 1.3, ACM, "neutral")
            k = (lt - 2.8) / 0.4
            if k < 0:
                ball(fx, 540, GROUND - 20)
            elif k <= 1:
                bx, by = arc((540, GROUND - 20), (GOAL_X - 80, GROUND - 260), k, 40)
                ball(fx, bx, by, lt * 20)
            else:
                bx, by = arc((GOAL_X - 80, GROUND - 260), (500, GROUND - 20), min(1, (k - 1) / 1.2), 160)
                ball(fx, bx, by, lt * 20)
                big = "saved"
        else:  # the final taker walks up... tension
            k = min(1, (lt - 4.2) / 1.5)
            person(d, lerp(240, 380, k), HIPY, dict(STAND, lean=3), ACM, "neutral", s=S, t=lt)
            ball(fx, 540, GROUND - 20)
    elif i == 10:
        score = (3, 3, "PENALTIES 3-2")
        goal(d, 0, lt)
        if lt < 1.2:
            keeper(d, lt, GK_L, dive_t=0.12, dive_dir=1, mood="happy" if lt > 0.5 else "neutral")
            kicker(d, 500, lt + 1.25, 1.3, ACM, "sad" if lt > 0.5 else "neutral")
            k = lt / 0.35
            if k <= 1:
                bx, by = arc((540, GROUND - 20), (GOAL_X - 90, GROUND - 60), k, 30)
            else:
                bx, by = arc((GOAL_X - 90, GROUND - 60), (520, GROUND - 20), min(1, (k - 1) / 2), 100)
            ball(fx, bx, by, lt * 20)
            big = "saved" if lt > 0.35 else None
        else:
            celeb = True
            for k, x in enumerate((220, 420, 640, 860)):
                j = abs(math.sin(lt * 5 + k)) * 80
                person(d, x, HIPY - j, dict(STAND, aL=(-150, -170), aR=(150, 170), lL=(-25, 10), lR=(25, -10)),
                       GK_L if k == 2 else LFC, "happy", s=S, t=lt)
            big = "champs"
    else:
        score = (3, 3, "PENALTIES 3-2")
        celeb = True
        big = "title"
    return score, big, celeb, rip


def trophy(size=1.0):
    w, h = int(300 * size), int(420 * size)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    gold, dark = (240, 200, 80, 255), (190, 150, 40, 255)
    s = size
    d.chord((60 * s, 20 * s, 240 * s, 260 * s), 0, 180, fill=gold)
    d.rectangle((60 * s, 20 * s, 240 * s, 140 * s), fill=gold)
    for side in (-1, 1):  # the "big ears"
        cx = 150 * s + side * 120 * s
        d.ellipse((cx - 55 * s, 40 * s, cx + 55 * s, 200 * s), outline=dark, width=int(22 * s))
    d.rectangle((130 * s, 250 * s, 170 * s, 330 * s), fill=dark)
    d.rounded_rectangle((70 * s, 330 * s, 230 * s, 400 * s), radius=int(10 * s), fill=(90, 60, 30, 255))
    d.ellipse((95 * s, 40 * s, 140 * s, 120 * s), fill=(255, 240, 170, 150))
    return img


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "output", "19-miracle-of-istanbul.mp4")
    wav = out + ".wav"
    events = shot_events()
    render_audio(wav, events)
    bg = stadium()
    crowd = crowd_layer()
    cap_cache = {}

    def caption(i, k):
        if (i, k) not in cap_cache:
            cap_cache[(i, k)] = text_block(" ".join(LINES[i].split()[:k]), 70, (255, 255, 255), W - 120, stroke=5)
        return cap_cache[(i, k)]

    bigs = {
        "goal": text_block("GOAL!", 190, (255, 225, 60), 900, stroke=7),
        "saved": text_block("SAVED!", 170, (120, 255, 140), 900, stroke=7),
        "miss": text_block("OVER THE BAR!", 120, (255, 255, 255), 1000, stroke=6),
        "33": text_block("3 - 3", 220, (255, 225, 60), 900, stroke=8),
        "champs": text_block("CHAMPIONS OF EUROPE", 110, (255, 225, 60), 1000, stroke=6),
    }
    title1 = text_block("THE MIRACLE OF ISTANBUL", 104, (255, 225, 60), 1000, stroke=6)
    title2 = pill("25 May 2005  ·  3-0 down at half-time", font(FONT_BOLD, 40), (20, 20, 20), (255, 255, 255, 240))
    cta = text_block("What's the greatest comeback you've ever seen?", 66, (255, 255, 255), W - 140, stroke=5)
    cta2 = pill("Follow for more football stories", font(FONT_BLACK, 46), (20, 20, 20), (255, 225, 60, 255))
    arrow = emoji_img("👇", 120)
    cup = trophy(1.0)
    sb_cache = {}

    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out,
    ], stdin=subprocess.PIPE)
    goal_times = [at for kind, at in events if kind in ("goal_l", "goal_m")]
    zoom, cx, cy = 1.0, W / 2, 1150.0
    confetti = []
    crng = np.random.default_rng(3)
    st = {"rip": 0.0}
    for fi in range(int(TOTAL * FPS)):
        t = fi / FPS
        i, lt = beat_at(t)
        frame = bg.copy()
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fxl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d, fx = ImageDraw.Draw(lay), ImageDraw.Draw(fxl)
        score, big, celeb, rip = draw_scene(i, lt, d, fx, st)
        st["rip"] = rip
        # crowd bounces when celebrating; scarves during the singing
        bounce = int(abs(math.sin(t * 9)) * 10) if celeb else int(2 * math.sin(t * 2))
        frame.alpha_composite(crowd, (0, 560 - bounce))
        if i == 3:
            sd = ImageDraw.Draw(frame)
            for x in range(20, W, 60):
                sw = 30 * math.sin(t * 3 + x * 0.05)
                sd.line((x, 640 - bounce, x + sw, 600 - bounce), fill=(220, 30, 40, 255), width=10)
        dim = {2: 120, 0: 40}.get(i, 0)
        if dim:
            frame.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 10, dim)))
        frame.alpha_composite(lay)
        frame.alpha_composite(fxl)
        recent = [g for g in goal_times if 0 <= t - g < 0.25]
        if recent:  # camera flash on goals
            frame.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(110 * (1 - (t - recent[0]) / 0.25)))))
        # confetti for big Liverpool moments
        if (i == 7 and lt < 1 / FPS) or (i == 10 and abs(lt - 1.2) < 0.5 / FPS):
            for _ in range(160):
                confetti.append([crng.uniform(0, W), crng.uniform(-300, 200), crng.uniform(-5, 5), crng.uniform(2, 8),
                                 crng.uniform(0, 6), tuple(int(c) for c in crng.choice([(220, 25, 40), (255, 225, 60), (255, 255, 255)]))])
        cdraw = ImageDraw.Draw(frame)
        for c in confetti:
            c[0] += c[2]
            c[1] += c[3]
            c[3] += 0.25
            c[4] += 0.2
            w_ = 12 * abs(math.cos(c[4])) + 3
            cdraw.rectangle((c[0] - w_, c[1] - 7, c[0] + w_, c[1] + 7), fill=c[5] + (255,))
        confetti = [c for c in confetti if c[1] < H + 40]

        # camera: punch toward the goal on goals and saves, pull back otherwise
        tz, tx, ty, rate = 1.0, W / 2, 1150, 0.05
        if big in ("goal", "saved"):
            tz, tx, ty, rate = 1.14, 760, 1320, 0.18
        elif i == 9 and lt > 4.2:
            tz, tx, ty, rate = 1.1, 600, 1350, 0.03
        elif i == 0:
            tz = 1.0 + 0.05 * min(1, lt / 6)
        zoom += (tz - zoom) * rate
        cx += (tx - cx) * rate
        cy += (ty - cy) * rate
        if zoom > 1.003:
            cw, ch = W / zoom, H / zoom
            x0 = min(max(cx - cw / 2, 0), W - cw)
            y0 = min(max(cy - ch / 2, 0), H - ch)
            frame = frame.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
        if recent:
            frame = Image.fromarray(np.roll(np.asarray(frame), int(8 * math.sin(t * 70)), axis=1))

        # overlays (not zoomed)
        if score not in sb_cache:
            sb_cache[score] = scoreboard(*score)
        paste_center(frame, sb_cache[score], W / 2, 245, 1, 1)
        nw = len(LINES[i].split())
        k = min(nw, max(1, int((lt - LEAD) / VO_DUR[i] * nw * 1.08) + 1)) if lt > LEAD else 0
        if big == "title":
            ft = lt - LEAD
            paste_center(frame, cup, W / 2, 880 + 10 * math.sin(t * 2), ease_back(ft / 0.6), min(1, max(0, ft) / 0.3))
            paste_center(frame, title1, W / 2, 470, 0.7 + 0.3 * ease_back(ft / 0.5), min(1, max(0, ft) / 0.3))
            paste_center(frame, title2, W / 2, 470 + title1.height / 2 + 50, ease_back((ft - 0.5) / 0.4), 1 if ft > 0.5 else 0)
            et = lt - LEAD - VO_DUR[i] - 0.3
            if et > 0:
                frame.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(min(1, et / 0.4) * 150))))
                paste_center(frame, cta, W / 2, 760, 0.8 + 0.2 * ease_back(et / 0.5), min(1, et / 0.3))
                paste_center(frame, cta2, W / 2, 760 + cta.height / 2 + 70, ease_back((et - 0.4) / 0.4), 1 if et > 0.4 else 0)
                paste_center(frame, arrow, W / 2, 1080 + 15 * math.sin(t * 6), ease_out((et - 0.7) / 0.3), 1 if et > 0.7 else 0)
        else:
            if k:
                paste_center(frame, caption(i, k), W / 2, 450, 1, 1)
            if big in bigs:
                paste_center(frame, bigs[big], W / 2 + 4 * math.sin(t * 40) * (big == "goal"), 760, 1.15, 1)
        dd = ImageDraw.Draw(frame)
        dd.rounded_rectangle((60, 120, W - 60, 132), radius=6, fill=(255, 255, 255, 80))
        dd.rounded_rectangle((60, 120, 60 + (W - 120) * t / TOTAL, 132), radius=6, fill=(255, 225, 60, 255))
        assert frame.size == (W, H)
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    with open(os.path.splitext(out)[0] + ".txt", "w") as f:
        f.write("3-0 down at half-time in a Champions League final… then this happened 😱 The Miracle of Istanbul, 2005. "
                "What's the greatest comeback you've ever seen? 👇\n\n"
                "#football #soccer #liverpool #championsleague #istanbul2005 #comeback #footballstory #shorts\n")
    print(f"✓ {out} ({TOTAL:.1f}s)")


if __name__ == "__main__":
    main()
