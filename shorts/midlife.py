#!/usr/bin/env python3
"""Short looping meme reel: "POV: what a mid-life crisis looks like at 42" over quick
extreme-sports cuts (free Pexels clips). No end card, so it loops cleanly.

Usage: python3 midlife.py
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate import FONT_BLACK, make_audio, paste_center, text_block  # noqa: E402
from reel_maker import BROLL, FPS, H, HERE, W, read_frames  # noqa: E402

BEAT = 60 / 112
SEGS = [("cliff/1.mp4", 3.4, 4 * BEAT), ("bungee/1.mp4", 13.4, 4 * BEAT),
        ("sky/3.mp4", 0.5, 4 * BEAT), ("para/4.mp4", 5.2, 4 * BEAT)]
OUT = os.path.join(HERE, "output", "40-midlife-crisis-at-42.mp4")
CREDITS = ["Alejandro De Roa", "lemapuche breton", "Djimmer Koster", "Pavel Danilyuk"]


def main():
    total = sum(s[2] for s in SEGS)
    cuts, acc = [], 0.0
    for s in SEGS:
        cuts.append(acc)
        acc += s[2]
    wav = OUT + ".wav"
    make_audio(wav, total, cuts, 11)
    cap = text_block("POV: what a mid-life crisis looks like at 42", 76, (255, 225, 70), W - 160, path=FONT_BLACK, stroke=6)
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT,
    ], stdin=subprocess.PIPE)
    t0 = 0.0
    for si, (path, start, dur) in enumerate(SEGS):
        frames = read_frames(os.path.join(BROLL, path), start, dur + 0.1)
        for k in range(int(round(dur * FPS))):
            img = Image.frombytes("RGB", (W, H), frames[min(k, len(frames) - 1)])
            lt = k / FPS
            z = 1.0 + 0.06 * (lt / dur) + 0.05 * max(0, 1 - lt / 0.15)
            cw, ch = W / z, H / z
            img = img.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2)).convert("RGBA")
            if lt < 0.05:
                img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 120)))
            paste_center(img, cap, W / 2, 420, 1, 1)
            ff.stdin.write(img.convert("RGB").tobytes())
        t0 += dur
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    with open(os.path.splitext(OUT)[0] + ".txt", "w") as f:
        f.write("POV: what a mid-life crisis looks like at 42 😂🪂 Tag someone who'd do this 👇\n\n"
                "#midlifecrisis #extremesports #adrenaline #pov #funny #shorts\n\n"
                "Footage: " + ", ".join(CREDITS) + " via Pexels (pexels.com)\n")
    print(f"✓ {OUT} ({total:.1f}s)")


if __name__ == "__main__":
    main()
