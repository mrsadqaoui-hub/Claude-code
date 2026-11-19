#!/usr/bin/env python3
"""Generate vertical 1080x1920 fact shorts (Reels / TikTok / YouTube Shorts).

Usage:  python3 generate.py [content.json] [output_dir]
Needs:  Pillow, numpy, ffmpeg on PATH.
"""
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
HOOK_S, FACT_S, CTA_S = 3.0, 3.8, 3.0
MYTH_S, MYTH_REVEAL = 5.6, 2.3     # myth shown, then struck through and fact revealed
QUIZ_S, QUIZ_REVEAL = 6.5, 5.0     # question + options, 3-2-1 countdown, answer
SR = 44100

FONT_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FONT_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FONT_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

# Keep text inside the area that platform UI (captions, buttons) doesn't cover.
SAFE_X = 100
SAFE_TOP, SAFE_BOTTOM = 330, 1450


def font(path, size):
    return ImageFont.truetype(path, size)


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_back(t):
    t = max(0.0, min(1.0, t))
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def text_block(text, size, color, max_w, path=FONT_BLACK, stroke=0, line_gap=1.18):
    """Render centred multi-line text to a tight RGBA image, shrinking to fit."""
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    while True:
        fnt = font(path, size)
        lines = wrap(probe, text, fnt, max_w)
        if len(lines) <= 6 or size < 50:
            break
        size -= 6
    lh = int(size * line_gap)
    img = Image.new("RGBA", (max_w + 40, lh * len(lines) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    for i, ln in enumerate(lines):
        x = (img.width - d.textlength(ln, font=fnt)) / 2
        sd.text((x + 4, 20 + i * lh + 6), ln, font=fnt, fill=(0, 0, 0, 150))
        d.text((x, 20 + i * lh), ln, font=fnt, fill=color,
               stroke_width=stroke, stroke_fill=(0, 0, 0))
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    return Image.alpha_composite(shadow, img)


def emoji_img(ch, size):
    fnt = font(FONT_EMOJI, 109)  # Noto Color Emoji only ships at 109px
    img = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((80, 80), ch, font=fnt, embedded_color=True, anchor="mm")
    bbox = img.getbbox() or (0, 0, 160, 160)
    img = img.crop(bbox)
    scale = size / max(img.size)
    return img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.LANCZOS)


def with_alpha(img, a):
    if a >= 1:
        return img
    out = img.copy()
    out.putalpha(out.getchannel("A").point(lambda v: int(v * max(0.0, a))))
    return out


def paste_center(base, img, cx, cy, scale=1.0, alpha=1.0):
    if alpha <= 0 or scale <= 0.01:
        return
    if scale != 1.0:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BILINEAR)
    img = with_alpha(img, alpha)
    base.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))


class Background:
    """Slow-drifting gradient with soft glowing blobs, cheap to render per frame."""

    def __init__(self, palette, seed):
        rng = np.random.default_rng(seed)
        c = np.array(palette, dtype=np.float32)
        ys = np.linspace(0, 1, H * 2)[:, None]
        # gradient c0 -> c1 -> c2 -> c1 -> c0 over double height, so it can scroll
        k = (np.sin(ys * math.pi * 2) + 1) / 2
        k2 = (np.cos(ys * math.pi * 2) + 1) / 2
        col = c[0] * (1 - k) + c[1] * k
        col = col * (1 - 0.5 * k2) + c[2] * 0.5 * k2
        strip = np.repeat(col[:, None, :], W, axis=1)
        xs = np.linspace(-1, 1, W)[None, :, None]
        strip = strip * (1 - 0.25 * xs ** 2)  # vignette at edges
        self.strip = np.clip(strip, 0, 255).astype(np.uint8)
        blob = Image.new("L", (520, 520), 0)
        ImageDraw.Draw(blob).ellipse((110, 110, 410, 410), fill=255)
        self.blob = blob.filter(ImageFilter.GaussianBlur(70))
        self.blobs = [
            (rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0.6, 1.4),
             rng.uniform(0, 6.28), tuple(int(v) for v in palette[i % 3]))
            for i in range(5)
        ]

    def frame(self, t):
        off = int((t * 40) % H)
        img = Image.fromarray(self.strip[off:off + H]).convert("RGBA")
        for bx, by, sp, ph, colr in self.blobs:
            x = bx + math.sin(t * 0.4 * sp + ph) * 160
            y = by + math.cos(t * 0.3 * sp + ph) * 220
            light = tuple(min(255, v + 90) for v in colr) + (0,)
            layer = Image.new("RGBA", self.blob.size, light)
            layer.putalpha(self.blob.point(lambda v: v * 0.35))
            img.alpha_composite(layer, (int(x - 260), int(y - 260)))
        return img


def pill(text, fnt, fg, bg):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    tw = d.textlength(text, font=fnt)
    h = int(fnt.size * 1.6)
    img = Image.new("RGBA", (int(tw + h), h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(img)
    dd.rounded_rectangle((0, 0, img.width - 1, h - 1), radius=h // 2, fill=bg)
    dd.text((img.width / 2, h / 2), text, font=fnt, fill=fg, anchor="mm")
    return img


def option_pill(text, w, bg, fg):
    fnt = font(FONT_BOLD, 58)
    h = 120
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=34, fill=bg)
    d.text((44, h / 2), text, font=fnt, fill=fg, anchor="lm")
    return img


def build_scenes(item):
    accent = tuple(item["accent"])
    maxw = W - 2 * SAFE_X
    scenes = [{
        "kind": "hook", "dur": HOOK_S,
        "title": text_block(item["hook"].upper(), 118, (255, 255, 255), maxw),
        "sub": pill(item["sub"], font(FONT_BOLD, 52), (20, 20, 20), accent + (255,)),
    }]
    for i, m in enumerate(item.get("myths", [])):
        scenes.append({
            "kind": "myth", "dur": MYTH_S, "reveal": MYTH_REVEAL,
            "mtag": pill("MYTH", font(FONT_BLACK, 50), (255, 255, 255), (220, 50, 60, 255)),
            "ftag": pill("FACT", font(FONT_BLACK, 50), (15, 40, 20), (90, 230, 120, 255)),
            "myth": text_block(m["myth"], 72, (255, 255, 255), maxw, path=FONT_BOLD),
            "fact": text_block(m["fact"], 72, (255, 255, 255), maxw, path=FONT_BOLD),
        })
    for i, q in enumerate(item.get("quiz", [])):
        opts = []
        for k, o in enumerate(q["options"]):
            label = f"{'ABC'[k]}   {o}"
            opts.append((option_pill(label, maxw, (255, 255, 255, 60), (255, 255, 255)),
                         option_pill(label, maxw, (90, 230, 120, 255), (15, 40, 20))))
        scenes.append({
            "kind": "quiz", "dur": QUIZ_S, "reveal": QUIZ_REVEAL,
            "num": pill(f"QUESTION {i + 1}/{len(item['quiz'])}", font(FONT_BLACK, 46), (20, 20, 20), accent + (255,)),
            "q": text_block(q["question"], 84, (255, 255, 255), maxw),
            "opts": opts, "answer": q["answer"],
            "digits": [text_block(str(d), 120, accent, 200) for d in (3, 2, 1)],
        })
    n = len(item.get("facts", []))
    for i, f in enumerate(item.get("facts", [])):
        scenes.append({
            "kind": "fact", "dur": FACT_S,
            "num": text_block(f"#{i + 1}", 150, accent, 400),
            "emoji": emoji_img(f["emoji"], 260),
            "text": text_block(f["text"], 92, (255, 255, 255), maxw, path=FONT_BOLD),
            "idx": i, "n": n,
        })
    scenes.append({
        "kind": "cta", "dur": CTA_S,
        "title": text_block(item["cta"], 104, (255, 255, 255), maxw),
        "pill": pill("FOLLOW FOR MORE", font(FONT_BLACK, 56), (20, 20, 20), accent + (255,)),
        "arrow": emoji_img("👇", 160),
    })
    return scenes


def draw_scene(base, sc, lt, accent):
    dur = sc["dur"]
    out = ease_out((lt - (dur - 0.25)) / 0.25)  # exit progress
    a_out = 1 - out
    if sc["kind"] == "hook":
        s = ease_back(lt / 0.45)
        paste_center(base, sc["title"], W / 2, 820, 0.6 + 0.4 * s, min(1, lt / 0.2) * a_out)
        p = ease_back((lt - 0.4) / 0.4)
        wob = 1 + 0.03 * math.sin(lt * 6)
        paste_center(base, sc["sub"], W / 2, 820 + sc["title"].height / 2 + 90, p * wob, min(1, p) * a_out)
    elif sc["kind"] == "fact":
        s = ease_back(lt / 0.35)
        bob = math.sin(lt * 3) * 12
        paste_center(base, sc["emoji"], W / 2, 560 + bob, s, min(1, lt / 0.15) * a_out)
        paste_center(base, sc["num"], W / 2, 330 + 60 * (1 - ease_out(lt / 0.3)), 1, min(1, lt / 0.3) * a_out)
        tt = ease_out((lt - 0.2) / 0.45)
        ty = 760 + sc["text"].height / 2 + 120 * (1 - tt) - 60 * out
        paste_center(base, sc["text"], W / 2, ty, 1, tt * a_out)
        # dots showing position in the list
        d = ImageDraw.Draw(base)
        n, gap = sc["n"], 44
        x0 = W / 2 - (n - 1) * gap / 2
        for k in range(n):
            r = 13 if k == sc["idx"] else 9
            fill = accent + (255,) if k <= sc["idx"] else (255, 255, 255, 110)
            d.ellipse((x0 + k * gap - r, SAFE_BOTTOM - r, x0 + k * gap + r, SAFE_BOTTOM + r), fill=fill)
    elif sc["kind"] == "myth":
        rv = sc["reveal"]
        mt = ease_out(lt / 0.35)
        dim = 1 - 0.45 * ease_out((lt - rv) / 0.3)
        paste_center(base, sc["mtag"], W / 2, 400, ease_back(lt / 0.35), mt * a_out)
        my_y = 430 + 50 + sc["myth"].height / 2
        paste_center(base, sc["myth"], W / 2, my_y + 80 * (1 - mt), 1, mt * dim * a_out)
        if lt > rv:  # strike-through the myth, then reveal the fact
            st = ease_out((lt - rv) / 0.25)
            d = ImageDraw.Draw(base)
            half = (W - 2 * SAFE_X) / 2 * st
            lh = int(72 * 1.18)
            nl = max(1, (sc["myth"].height - 40) // lh)
            top = my_y - sc["myth"].height / 2 + 20
            for li in range(nl):
                ly = top + li * lh + lh * 0.5
                d.line((W / 2 - half, ly, W / 2 + half, ly), fill=(230, 50, 60, int(255 * a_out)), width=8)
            ft = ease_out((lt - rv - 0.2) / 0.4)
            fy = my_y + sc["myth"].height / 2 + 110
            paste_center(base, sc["ftag"], W / 2, fy, ease_back((lt - rv - 0.2) / 0.35), ft * a_out)
            paste_center(base, sc["fact"], W / 2, fy + 50 + sc["fact"].height / 2 + 80 * (1 - ft), 1, ft * a_out)
    elif sc["kind"] == "quiz":
        rv = sc["reveal"]
        paste_center(base, sc["num"], W / 2, 330, ease_back(lt / 0.35), min(1, lt / 0.2) * a_out)
        qt = ease_out((lt - 0.1) / 0.4)
        qy = 400 + sc["q"].height / 2
        paste_center(base, sc["q"], W / 2, qy + 60 * (1 - qt), 1, qt * a_out)
        y0 = max(qy + sc["q"].height / 2 + 120, 860)
        for k, (normal, right) in enumerate(sc["opts"]):
            ot = ease_out((lt - 0.5 - k * 0.15) / 0.35)
            x = W / 2 + 300 * (1 - ot)
            if lt < rv:
                paste_center(base, normal, x, y0 + k * 150, 1, ot * a_out)
            elif k == sc["answer"]:
                paste_center(base, right, x, y0 + k * 150, 1 + 0.06 * math.sin(min(1, (lt - rv) / 0.3) * math.pi), a_out)
            else:
                paste_center(base, normal, x, y0 + k * 150, 1, 0.35 * a_out)
        cd_start = rv - 3.0
        if cd_start <= lt < rv:  # 3-2-1 countdown with a draining ring
            k = int(lt - cd_start)
            frac = (lt - cd_start) - k
            cy = y0 + 3 * 150 + 40
            d = ImageDraw.Draw(base)
            d.arc((W / 2 - 85, cy - 85, W / 2 + 85, cy + 85), -90, -90 + 360 * (1 - (lt - cd_start) / 3),
                  fill=accent + (255,), width=12)
            paste_center(base, sc["digits"][k], W / 2, cy, 1.25 - 0.25 * ease_out(frac / 0.3), 1)
    else:
        s = ease_back(lt / 0.45)
        paste_center(base, sc["title"], W / 2, 700, 0.7 + 0.3 * s, min(1, lt / 0.2))
        pulse = 1 + 0.05 * math.sin(lt * 7)
        p = ease_back((lt - 0.35) / 0.4)
        paste_center(base, sc["pill"], W / 2, 700 + sc["title"].height / 2 + 120, p * pulse, min(1, p))
        paste_center(base, sc["arrow"], W / 2, 1180 + math.sin(lt * 6) * 25, ease_out((lt - 0.6) / 0.3), 1)


def make_audio(path, dur, cuts, seed):
    """Upbeat synth loop: kick, hats, chord pad, bass, plus a pop on every cut."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, dtype=np.float32)
    bpm = 112
    beat = 60 / bpm
    prog = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]  # Am F C G
    if seed % 2:
        prog = [[50, 53, 57], [55, 58, 62], [48, 52, 55], [53, 57, 60]]  # Dm Gm C F

    def hz(m):
        return 440 * 2 ** ((m - 69) / 12)

    bar = beat * 4
    for b in range(int(dur / bar) + 1):
        start = int(b * bar * SR)
        end = min(n, int((b + 1) * bar * SR))
        if start >= n:
            break
        tt = t[start:end] - b * bar
        env = np.minimum(1, tt / 0.3) * np.minimum(1, (bar - tt) / 0.3)
        ch = prog[b % 4]
        pad = sum(np.sin(2 * np.pi * hz(m) * tt) + 0.3 * np.sin(2 * np.pi * hz(m + 12) * tt * 1.003) for m in ch)
        out[start:end] += 0.045 * pad * env
        for q in range(8):  # eighth-note bass
            bs = start + int(q * beat / 2 * SR)
            be = min(end, bs + int(beat / 2 * SR))
            if bs >= end:
                break
            bt = np.arange(be - bs) / SR
            out[bs:be] += 0.12 * np.sign(np.sin(2 * np.pi * hz(ch[0] - 12) * bt)) * np.exp(-bt * 9) * 0.6

    for k in range(int(dur / beat) + 1):  # kick on every beat
        s = int(k * beat * SR)
        e = min(n, s + int(0.25 * SR))
        if s >= n:
            break
        kt = np.arange(e - s) / SR
        f = 50 + 110 * np.exp(-kt * 30)
        out[s:e] += 0.55 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-kt * 14)
    for k in range(int(dur / (beat / 2)) + 1):  # hats on eighths
        s = int((k * beat / 2 + (beat / 4 if k % 2 else 0) * 0) * SR)
        e = min(n, s + int(0.05 * SR))
        if s >= n:
            break
        ht = np.arange(e - s) / SR
        noise = rng.standard_normal(e - s)
        noise = noise - np.convolve(noise, np.ones(3) / 3, mode="same")
        out[s:e] += (0.10 if k % 2 else 0.05) * noise * np.exp(-ht * 70)
    for c in cuts:  # whoosh/pop
        s = int(c * SR)
        e = min(n, s + int(0.18 * SR))
        if s >= n:
            continue
        pt = np.arange(e - s) / SR
        out[s:e] += 0.3 * np.sin(2 * np.pi * (900 - 2500 * pt) * pt) * np.exp(-pt * 25)

    fade = np.minimum(1, np.minimum(t / 0.3, (dur - t) / 0.8))
    out *= fade
    out = np.tanh(out * 1.2) * 0.8
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def render(item, outdir, seed):
    scenes = build_scenes(item)
    total = sum(s["dur"] for s in scenes)
    nframes = int(total * FPS)
    bg = Background(item["palette"], seed)
    accent = tuple(item["accent"])
    starts, acc = [], 0.0
    for s in scenes:
        starts.append(acc)
        acc += s["dur"]

    wav = os.path.join(outdir, f".{item['slug']}.wav")
    cuts = starts + [st + sc["reveal"] for st, sc in zip(starts, scenes) if "reveal" in sc]
    make_audio(wav, total, cuts, seed)
    mp4 = os.path.join(outdir, f"{item['slug']}.mp4")
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav,
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", mp4,
    ], stdin=subprocess.PIPE)

    for fi in range(nframes):
        t = fi / FPS
        si = max(i for i, st in enumerate(starts) if st <= t)
        frame = bg.frame(t)
        draw_scene(frame, scenes[si], t - starts[si], accent)
        d = ImageDraw.Draw(frame)  # progress bar across the top
        d.rounded_rectangle((60, 120, W - 60, 132), radius=6, fill=(255, 255, 255, 70))
        d.rounded_rectangle((60, 120, 60 + (W - 120) * (t / total), 132), radius=6, fill=accent + (255,))
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    if ff.returncode:
        raise SystemExit(f"ffmpeg failed for {item['slug']}")

    with open(os.path.join(outdir, f"{item['slug']}.txt"), "w") as f:
        f.write(item["caption"] + "\n\n" + " ".join(item["hashtags"]) + "\n")
    print(f"✓ {mp4}  ({total:.1f}s)")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    content = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "content.json")
    outdir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "output")
    os.makedirs(outdir, exist_ok=True)
    with open(content) as f:
        items = json.load(f)
    only = os.environ.get("ONLY")
    for i, item in enumerate(items):
        if only and only not in item["slug"]:
            continue
        render(item, outdir, seed=i + 1)


if __name__ == "__main__":
    main()
