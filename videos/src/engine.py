"""Small animation engine for vertical explainer videos (PIL frames piped to ffmpeg)."""
import math, subprocess
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FD = "/usr/share/fonts/opentype/inter/"
NAVY = (18, 32, 61); TEAL = (32, 178, 170); GOLD = (247, 190, 59)
CORAL = (255, 111, 97); WHITE = (255, 255, 255); SOFT = (170, 190, 220)
DARKGOLD = (200, 140, 20); GREEN = (90, 200, 120); BG2 = (14, 28, 56)

_FC = {}
def font(w, s):
    s = max(4, int(s))
    if (w, s) not in _FC: _FC[(w, s)] = ImageFont.truetype(FD + f"Inter-{w}.otf", s)
    return _FC[(w, s)]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(t): t = clamp(t); return 1 - (1 - t) ** 3
def back(t):
    t = clamp(t); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
def prog(t, a, b): return clamp((t - a) / (b - a))
def lerp(a, b, t): return a + (b - a) * t
def mix(c1, c2, t): return tuple(int(lerp(a, b, clamp(t))) for a, b in zip(c1, c2))

def background(t):
    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img)
    top, bot = (24, 44, 84), (10, 20, 42)
    for y in range(0, H, 8):
        d.rectangle([0, y, W, y + 8], fill=mix(top, bot, y / H))
    for i in range(14):
        x = (i * 173 + t * 18 * (1 + i % 3)) % (W + 100) - 50
        y = (i * 311) % H + math.sin(t * 0.8 + i) * 30
        r = 6 + (i % 4) * 4
        d.ellipse([x - r, y - r, x + r, y + r], fill=(40, 64, 110))
    return img, d

def text_c(d, y, s, f, fill, alpha=1.0, x=None):
    if alpha <= 0: return
    col = mix(BG2, fill, alpha)
    w = d.textlength(s, font=f)
    d.text(((W - w) / 2 if x is None else x, y), s, font=f, fill=col)

def pop_text(d, t, start, y, s, size=72, color=WHITE, weight="ExtraBold"):
    """Text that slides up and fades in at `start`."""
    p = ease(prog(t, start, start + 0.5))
    if p > 0: text_c(d, y + (1 - p) * 50, s, font(weight, size), color, p)

def title_block(d, t, a, lines, y0, size=96, color=WHITE, hl=None, gap=22):
    for i, ln in enumerate(lines):
        c = hl if (hl and i == len(lines) - 1) else color
        pop_text(d, t, a + i * 0.25, y0 + i * (size + gap), ln, size, c)

def coin(d, x, y, r):
    if r < 3: return
    d.ellipse([x - r, y - r, x + r, y + r], fill=DARKGOLD)
    d.ellipse([x - r * 0.86, y - r * 0.86, x + r * 0.86, y + r * 0.86], fill=GOLD)
    f = font("Black", r * 1.1)
    w = d.textlength("$", font=f)
    d.text((x - w / 2, y - r * 0.72), "$", font=f, fill=DARKGOLD)

def badge(d, cx, cy, label, s, color, r0=70):
    r = r0 * s
    if r < 3: return
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    f = font("Black", 80 * s * r0 / 70 * (1 if len(str(label)) == 1 else 0.55))
    bb = d.textbbox((0, 0), str(label), font=f)
    d.text((cx - (bb[2] + bb[0]) / 2, cy - (bb[3] + bb[1]) / 2), str(label), font=f, fill=NAVY)

def person(d, x, y, s=1.0, col=(255, 200, 80), skin=(240, 200, 160)):
    """Simple cartoon character: yellow hoodie, dark hair. (x, y) = feet."""
    if s <= 0.02: return
    def R(a, b, c, e, **k): d.rounded_rectangle([x + a * s, y + b * s, x + c * s, y + e * s], **k)
    R(-40, -120, -8, 0, radius=int(12 * s), fill=(60, 90, 150))        # legs
    R(8, -120, 40, 0, radius=int(12 * s), fill=(60, 90, 150))
    R(-60, -280, 60, -110, radius=int(40 * s), fill=col)               # hoodie
    d.ellipse([x - 50 * s, y - 390 * s, x + 50 * s, y - 290 * s], fill=skin)  # head
    d.chord([x - 54 * s, y - 398 * s, x + 54 * s, y - 320 * s], 180, 360, fill=(40, 30, 30))  # hair
    d.ellipse([x - 22 * s, y - 345 * s, x - 10 * s, y - 333 * s], fill=NAVY)
    d.ellipse([x + 10 * s, y - 345 * s, x + 22 * s, y - 333 * s], fill=NAVY)
    d.arc([x - 20 * s, y - 330 * s, x + 20 * s, y - 305 * s], 20, 160, fill=NAVY, width=max(2, int(5 * s)))

def clock(d, cx, cy, R, t, rim=CORAL):
    if R < 5: return
    d.ellipse([cx - R - 12, cy - R - 12, cx + R + 12, cy + R + 12], fill=rim)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=WHITE)
    for k in range(12):
        a = k * math.pi / 6
        d.line([cx + math.cos(a) * R * .82, cy + math.sin(a) * R * .82, cx + math.cos(a) * R * .92, cy + math.sin(a) * R * .92], fill=NAVY, width=6)
    ang = -math.pi / 2 + t * 2.4
    d.line([cx, cy, cx + math.cos(ang) * R * .75, cy + math.sin(ang) * R * .75], fill=NAVY, width=10)
    d.line([cx, cy, cx + math.cos(ang / 12) * R * .5, cy + math.sin(ang / 12) * R * .5], fill=NAVY, width=14)
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=rim)

def money(v):
    return f"${v/1000:,.0f}K" if v >= 10000 else f"${v:,.0f}"

def follow_card(d, t, start, y=1700):
    a = ease(prog(t, start, start + 0.6))
    if a <= 0: return
    d.rounded_rectangle([200, y, 880, y + 90], 45, fill=mix(BG2, CORAL, a))
    text_c(d, y + 18, "Follow for more", font("Bold", 50), WHITE, a)
    text_c(d, y + 130, "Education, not financial advice.", font("Medium", 30), SOFT, a)

def render(scenes, out, extra_frame=None):
    """scenes: list of (duration, fn(img, d, local_t)). Crossfades between scenes."""
    total = sum(s[0] for s in scenes)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium", out],
                          stdin=subprocess.PIPE)
    for fi in range(int(total * FPS)):
        t = fi / FPS; acc = 0
        img, d = background(t)
        for i, (dur, fn) in enumerate(scenes):
            if acc <= t < acc + dur or i == len(scenes) - 1:
                lt = t - acc
                fn(img, d, lt)
                fin = 1 if i == 0 else prog(lt, 0, 0.25)
                fout = 1 if i == len(scenes) - 1 else 1 - prog(lt, dur - 0.25, dur)
                f = min(fin, fout)
                if f < 1: img = Image.blend(Image.new("RGB", (W, H), (10, 20, 42)), img, clamp(f))
                break
            acc += dur
        ff.stdin.write(img.tobytes())
    ff.stdin.close(); ff.wait()
    return total
