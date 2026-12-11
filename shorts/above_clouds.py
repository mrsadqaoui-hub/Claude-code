#!/usr/bin/env python3
""""Life is better up here" aerial montage: skydiving canopies, paragliding, bungee and
cliff jumps from the free Pexels clips we already have, cut on an epic soundtrack.
Minimal text (hook + end question), like the freefall reels that go viral.

Usage: python3 above_clouds.py
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate import FONT_BLACK, ease_back, font, paste_center, pill, text_block  # noqa: E402
from reel_maker import BROLL, FPS, H, HERE, W, read_frames, soundtrack  # noqa: E402

B = 0.9  # epic soundtrack drum interval
SEGS = [("sky/5.mp4", 10.0, 3 * B), ("sky/3.mp4", 0.0, 2 * B), ("para/4.mp4", 3.0, 2 * B),
        ("bungee/1.mp4", 13.0, 2 * B), ("sky/5.mp4", 40.0, 2 * B), ("para/2.mp4", 2.0, 2 * B),
        ("cliff/3.mp4", 2.0, 2 * B), ("sky/4.mp4", 6.0, 2 * B), ("para/1.mp4", 1.0, 2 * B),
        ("sky/2.mp4", 3.0, 2 * B), ("para/3.mp4", 6.0, 2 * B), ("sky/5.mp4", 60.0, 3 * B)]
OUT = os.path.join(HERE, "output", "47-life-is-better-up-here.mp4")
CREDITS = ["Sarowar Hussain", "Djimmer Koster", "Andrius Stakionis", "Muhammed siyad", "Pavel Danilyuk",
           "Stephan Leuzinger", "Maryna Pryvalova", "NQPPresents", "lemapuche breton", "Logan Voss"]


def main():
    total = sum(s[2] for s in SEGS)
    cuts, acc = [], 0.0
    for s in SEGS:
        cuts.append(acc)
        acc += s[2]
    wav = OUT + ".wav"
    soundtrack(wav, total, cuts[1:], "epic")
    hook = text_block("Life is better up here", 96, (255, 255, 255), W - 160, path=FONT_BLACK, stroke=7)
    cta = text_block("Would you jump?", 104, (255, 230, 90), W - 140, stroke=7)
    cta2 = pill("Follow for more", font(FONT_BLACK, 50), (20, 20, 20), (255, 230, 90, 255))
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT,
    ], stdin=subprocess.PIPE)
    t0 = 0.0
    for si, (path, start, dur) in enumerate(SEGS):
        frames = read_frames(os.path.join(BROLL, path), start, dur + 0.1)
        last = si == len(SEGS) - 1
        for k in range(int(round(dur * FPS))):
            img = Image.frombytes("RGB", (W, H), frames[min(k, len(frames) - 1)])
            lt, t = k / FPS, t0 + k / FPS
            z = 1.0 + 0.07 * (lt / dur) + (0.04 * max(0, 1 - lt / 0.2) if si else 0)
            cw, ch = W / z, H / z
            img = img.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2)).convert("RGBA")
            if si and lt < 0.08:
                img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(150 * (1 - lt / 0.08)))))
            if si == 0:
                paste_center(img, hook, W / 2, 440, 0.85 + 0.15 * ease_back(min(1, lt / 0.4)), min(1, lt / 0.2))
            elif last:
                paste_center(img, cta, W / 2, 430, 0.8 + 0.2 * ease_back(min(1, lt / 0.4)), min(1, lt / 0.2))
                if lt > 0.4:
                    paste_center(img, cta2, W / 2, 430 + cta.height / 2 + 60, ease_back(min(1, (lt - 0.4) / 0.4)), 1)
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((60, 120, W - 60, 132), radius=6, fill=(255, 255, 255, 90))
            d.rounded_rectangle((60, 120, 60 + (W - 120) * t / total, 132), radius=6, fill=(255, 230, 90, 255))
            ff.stdin.write(img.convert("RGB").tobytes())
        t0 += dur
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    with open(os.path.splitext(OUT)[0] + ".txt", "w") as f:
        f.write("Life is better up here ☁️🪂 Would you jump? 👇\n\n"
                "#skydiving #paragliding #freefall #adrenaline #extremesports #shorts\n\n"
                "Footage: " + ", ".join(CREDITS) + " via Pexels (pexels.com)\n")
    print(f"✓ {OUT} ({total:.1f}s)")


if __name__ == "__main__":
    main()
