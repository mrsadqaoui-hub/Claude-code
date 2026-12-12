"""Render a ~30s vertical animated explainer: 'The 3 Ways People Earn Money'."""
import math, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
DUR = 32.0
OUT = sys.argv[1]

FD = "/usr/share/fonts/opentype/inter/"
_FC = {}
def font(w, s):
    s = max(4, int(s))
    if (w, s) not in _FC: _FC[(w, s)] = ImageFont.truetype(FD + f"Inter-{w}.otf", s)
    return _FC[(w, s)]

NAVY = (18, 32, 61); TEAL = (32, 178, 170); GOLD = (247, 190, 59)
CORAL = (255, 111, 97); WHITE = (255, 255, 255); SOFT = (170, 190, 220)
DARKGOLD = (200, 140, 20)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(t): t = clamp(t); return 1 - (1 - t) ** 3
def back(t):
    t = clamp(t); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
def prog(t, a, b): return clamp((t - a) / (b - a))
def lerp(a, b, t): return a + (b - a) * t
def mix(c1, c2, t): return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))

def background(t):
    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img)
    top, bot = (24, 44, 84), (10, 20, 42)
    for y in range(0, H, 8):
        d.rectangle([0, y, W, y + 8], fill=mix(top, bot, y / H))
    # floating soft dots
    for i in range(14):
        x = (i * 173 + t * 18 * (1 + i % 3)) % (W + 100) - 50
        y = (i * 311) % H + math.sin(t * 0.8 + i) * 30
        r = 6 + (i % 4) * 4
        d.ellipse([x - r, y - r, x + r, y + r], fill=(40, 64, 110))
    return img, d

def text_c(d, y, s, f, fill, alpha=1.0, bg=None):
    if alpha <= 0: return
    col = mix(bg or NAVY, fill, alpha) if alpha < 1 else fill
    w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=col)

def title_block(d, t, a, lines, y0, size=92, color=WHITE, hl=None):
    """Lines slide up and fade in one after another."""
    f = font("ExtraBold", size)
    for i, ln in enumerate(lines):
        p = ease(prog(t, a + i * 0.25, a + i * 0.25 + 0.6))
        if p <= 0: continue
        y = y0 + i * (size + 22) + (1 - p) * 60
        c = hl if (hl and i == len(lines) - 1) else color
        text_c(d, y, ln, f, c, p, bg=(20, 36, 70))

def coin(d, x, y, r, a=1.0):
    if r < 3: return
    d.ellipse([x - r, y - r, x + r, y + r], fill=DARKGOLD)
    d.ellipse([x - r * 0.86, y - r * 0.86, x + r * 0.86, y + r * 0.86], fill=GOLD)
    f = font("Black", int(r * 1.1))
    w = d.textlength("$", font=f)
    d.text((x - w / 2, y - r * 0.72), "$", font=f, fill=DARKGOLD)

def badge(d, cx, cy, n, s, color):
    r = 70 * s
    if r <= 0: return
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    f = font("Black", int(80 * s) or 1)
    w = d.textlength(str(n), font=f)
    d.text((cx - w / 2, cy - 52 * s), str(n), font=f, fill=NAVY)

# ---------------- scenes ----------------
def scene_hook(img, d, t):  # 0 - 6.5
    title_block(d, t, 0.2, ["There are only", "3 ways", "to make money."], 260, 110, hl=None)
    # three doors
    cols = [CORAL, TEAL, GOLD]
    for i in range(3):
        s = back(prog(t, 1.4 + i * 0.25, 2.0 + i * 0.25))
        if s <= 0: continue
        cx = 230 + i * 310; base = 1380
        w, h = 220 * s, 380 * s
        glow = 0.5 + 0.5 * math.sin(t * 3 + i)
        d.rounded_rectangle([cx - w / 2 - 10, base - h - 10, cx + w / 2 + 10, base + 10], 30, fill=mix(NAVY, cols[i], 0.35 + 0.15 * glow))
        d.rounded_rectangle([cx - w / 2, base - h, cx + w / 2, base], 24, fill=cols[i])
        d.ellipse([cx + w / 2 - 50 * s, base - h * 0.3 - 12 * s, cx + w / 2 - 26 * s, base - h * 0.3 + 12 * s], fill=NAVY)
        f = font("Black", max(1, int(130 * s)))
        ww = d.textlength(str(i + 1), font=f)
        d.text((cx - ww / 2, base - h + 60 * s), str(i + 1), font=f, fill=NAVY)
    # crowd rushing to door 1
    p = prog(t, 3.2, 5.5)
    if p > 0:
        for k in range(12):
            st = clamp(p * 1.6 - k * 0.05)
            x = lerp(900 + (k % 4) * 40, 230 + (k % 3 - 1) * 50, ease(st))
            y = 1490 + (k // 4) * 60 + math.sin(t * 12 + k) * 6
            col = mix(SOFT, WHITE, (k % 3) / 3)
            d.ellipse([x - 22, y - 70, x + 22, y - 26], fill=col)
            d.rounded_rectangle([x - 28, y - 22, x + 28, y + 40], 20, fill=col)
    a = ease(prog(t, 4.0, 4.6))
    text_c(d, 1760, "Most people only use the weakest one.", font("Bold", 52), CORAL, a, bg=(12, 24, 48))

def scene_time(img, d, t):  # 6.5 - 13.5
    badge(d, W / 2, 230, 1, back(prog(t, 0, 0.5)), CORAL)
    title_block(d, t, 0.3, ["Trade time", "for money"], 360, 100)
    # clock
    s = back(prog(t, 0.6, 1.2)); cx, cy, R = 330, 900, 190 * s
    if R > 0:
        d.ellipse([cx - R - 14, cy - R - 14, cx + R + 14, cy + R + 14], fill=CORAL)
        d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=WHITE)
        for k in range(12):
            a = k * math.pi / 6
            d.line([cx + math.cos(a) * R * 0.82, cy + math.sin(a) * R * 0.82, cx + math.cos(a) * R * 0.92, cy + math.sin(a) * R * 0.92], fill=NAVY, width=8)
        ang = -math.pi / 2 + t * 2.4
        d.line([cx, cy, cx + math.cos(ang) * R * 0.75, cy + math.sin(ang) * R * 0.75], fill=NAVY, width=12)
        d.line([cx, cy, cx + math.cos(ang / 12) * R * 0.5, cy + math.sin(ang / 12) * R * 0.5], fill=NAVY, width=16)
        d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=CORAL)
    # coins drop in time with the clock
    for k in range(6):
        ct = (t - 1.5 - k * 0.7)
        if 0 < ct < 1.2:
            y = lerp(700, 1080, ease(ct / 1.2)); coin(d, 330 + (k % 3 - 1) * 60, y, 34)
    # bar chart hitting ceiling
    ceil_y = 820
    d.line([600, ceil_y, 980, ceil_y], fill=CORAL, width=10) if t > 1.0 else None
    if t > 1.0:
        f = font("Bold", 38); d.text((640, ceil_y - 60), "24 hours / day", font=f, fill=CORAL)
    for i in range(4):
        hgt = ease(prog(t, 1.5 + i * 0.4, 2.3 + i * 0.4)) * (180 + i * 170)
        top = max(1120 - hgt, ceil_y + 8)
        x0 = 620 + i * 92
        if hgt > 0: d.rounded_rectangle([x0, top, x0 + 70, 1120], 12, fill=TEAL if top > ceil_y + 8 else CORAL)
    shake = math.sin(t * 40) * 6 if 3.5 < t < 4.0 else 0
    a = ease(prog(t, 3.6, 4.2))
    text_c(d, 1300 + shake, "Your income is", font("ExtraBold", 72), WHITE, a, bg=(12, 24, 48))
    text_c(d, 1390 + shake, "capped by your time.", font("ExtraBold", 72), CORAL, a, bg=(12, 24, 48))
    a2 = ease(prog(t, 4.8, 5.4))
    text_c(d, 1560, "Stop working → the money stops.", font("SemiBold", 50), SOFT, a2, bg=(12, 24, 48))

def scene_invest(img, d, t):  # 13.5 - 20.5
    badge(d, W / 2, 230, 2, back(prog(t, 0, 0.5)), TEAL)
    title_block(d, t, 0.3, ["Make your money", "work for you"], 360, 92)
    ground = 1250
    d.rounded_rectangle([140, ground, 940, ground + 60], 30, fill=(70, 110, 80))
    # seed coin falls into soil
    p = ease(prog(t, 0.6, 1.3))
    if t < 1.6: coin(d, W / 2, lerp(700, ground - 10, p), 40)
    g = ease(prog(t, 1.4, 4.5))
    if g > 0:
        th = 420 * g
        d.rounded_rectangle([W / 2 - 18, ground - th, W / 2 + 18, ground + 10], 12, fill=(150, 100, 60))
        for side in (-1, 1):
            bx = W / 2 + side * 120 * g; by = ground - th * 0.6
            d.line([W / 2, ground - th * 0.45, bx, by], fill=(150, 100, 60), width=int(14 * g) + 1)
        leaves = [(-150, -0.62), (150, -0.62), (0, -1.05), (-90, -0.88), (90, -0.88), (-200, -0.5), (200, -0.5), (0, -0.75)]
        for k, (dx, fy) in enumerate(leaves):
            lp = back(prog(t, 2.0 + k * 0.28, 2.5 + k * 0.28))
            if lp > 0:
                x = W / 2 + dx * g; y = ground + th * fy
                d.ellipse([x - 70 * lp, y - 60 * lp, x + 70 * lp, y + 60 * lp], fill=TEAL)
                coin(d, x, y, 28 * lp)
    # compounding curve
    cp = prog(t, 2.0, 5.0)
    if cp > 0:
        pts = []
        for k in range(int(60 * cp) + 1):
            u = k / 60; pts.append((160 + u * 760, 1600 - (math.exp(u * 2.6) - 1) / (math.exp(2.6) - 1) * 220))
        if len(pts) > 1: d.line(pts, fill=GOLD, width=10, joint="curve")
        f = font("Bold", 40); d.text((160, 1630), "Growth builds on growth = compounding", font=f, fill=GOLD)
    a = ease(prog(t, 4.8, 5.4))
    text_c(d, 1730, "Learn first. Start small. Think long term.", font("SemiBold", 46), SOFT, a, bg=(12, 24, 48))

def scene_streams(img, d, t):  # 20.5 - 27
    badge(d, W / 2, 230, 3, back(prog(t, 0, 0.5)), GOLD)
    title_block(d, t, 0.3, ["Build multiple", "income streams"], 360, 92, hl=GOLD)
    # piggy bank
    s = back(prog(t, 0.6, 1.2)); px, py = W / 2, 1300
    if s > 0:
        d.ellipse([px - 200 * s, py - 150 * s, px + 200 * s, py + 150 * s], fill=CORAL)
        d.ellipse([px + 150 * s, py - 50 * s, px + 250 * s, py + 50 * s], fill=CORAL)
        d.ellipse([px + 195 * s, py - 20 * s, px + 215 * s, py + 0 * s], fill=NAVY)
        d.polygon([(px - 120 * s, py - 120 * s), (px - 60 * s, py - 210 * s), (px - 20 * s, py - 130 * s)], fill=CORAL)
        d.ellipse([px + 60 * s, py - 70 * s, px + 90 * s, py - 40 * s], fill=NAVY)
        for lx in (-110, 90):
            d.rounded_rectangle([px + lx * s, py + 110 * s, px + (lx + 50) * s, py + 200 * s], 14, fill=CORAL)
        d.rounded_rectangle([px - 60 * s, py - 150 * s, px + 40 * s, py - 136 * s], 6, fill=NAVY)
    labels = [("Freelance", 180, 760), ("Digital product", 540, 690), ("Side business", 900, 760), ("Investments", 180, 1600), ("Royalties", 900, 1600)]
    for k, (lab, sx, sy) in enumerate(labels):
        lp = back(prog(t, 1.0 + k * 0.3, 1.5 + k * 0.3))
        if lp <= 0: continue
        r = 62 * lp
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=TEAL)
        f = font("Bold", 34); w = d.textlength(lab, font=f)
        d.text((clamp(sx - w / 2, 20, W - w - 20), sy + 75), lab, font=f, fill=WHITE)
        # coins flowing from icon to piggy bank
        for j in range(3):
            u = ((t - 1.6 - k * 0.3) * 0.7 + j / 3) % 1
            if t > 1.6 + k * 0.3:
                coin(d, lerp(sx, px, u), lerp(sy, py - 140, u) - math.sin(u * math.pi) * 80, 22)
    a = ease(prog(t, 3.8, 4.4))
    text_c(d, 1800, "Money that comes in even while you sleep.", font("SemiBold", 44), GOLD, a, bg=(12, 24, 48))

def scene_end(img, d, t):  # 27 - 32
    title_block(d, t, 0.1, ["Don't build 5.", "Build ONE."], 420, 110, hl=GOLD)
    # spinning plates
    for i in range(3):
        s = back(prog(t, 1.0 + i * 0.5, 1.5 + i * 0.5))
        if s <= 0: continue
        cx = 270 + i * 270; top = 1050
        d.line([cx, top, cx, top + 420], fill=SOFT, width=10)
        wob = math.sin(t * 9 + i) * 0.15
        wd = 120 * s * (1 + wob)
        d.ellipse([cx - wd, top - 28 * s, cx + wd, top + 28 * s], fill=[CORAL, TEAL, GOLD][i])
        d.ellipse([cx - wd * 0.5, top - 12 * s, cx + wd * 0.5, top + 12 * s], fill=WHITE)
    a = ease(prog(t, 2.4, 3.0))
    text_c(d, 1600, "Then add another.", font("ExtraBold", 72), WHITE, a, bg=(12, 24, 48))
    a2 = ease(prog(t, 3.2, 3.8))
    d.rounded_rectangle([200, 1720, 880, 1810], 45, fill=mix((12, 24, 48), CORAL, a2))
    text_c(d, 1738, "Follow for more", font("Bold", 50), WHITE, a2, bg=CORAL)
    text_c(d, 1850, "Education, not financial advice.", font("Medium", 30), SOFT, a2, bg=(12, 24, 48))

SCENES = [(0.0, 6.5, scene_hook), (6.5, 13.5, scene_time), (13.5, 20.5, scene_invest), (20.5, 27.0, scene_streams), (27.0, DUR, scene_end)]

ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium", OUT], stdin=subprocess.PIPE)
n = int(DUR * FPS)
for fi in range(n):
    t = fi / FPS
    img, d = background(t)
    for a, b, fn in SCENES:
        if a <= t < b:
            lt = t - a
            fn(img, d, lt)
            # fade between scenes
            fade = min(prog(lt, 0, 0.25), 1 - prog(lt, b - a - 0.25, b - a)) if fn is not scene_hook else 1 - prog(lt, b - a - 0.25, b - a)
            if fn is scene_end: fade = prog(lt, 0, 0.25)
            if fade < 1:
                img = Image.blend(Image.new("RGB", (W, H), (10, 20, 42)), img, clamp(fade))
            break
    ff.stdin.write(img.tobytes())
ff.stdin.close(); ff.wait()
print("done", OUT)
