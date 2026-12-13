#!/usr/bin/env python3
"""Pure reels: footage + music only. No subtitles, no on-screen text, no progress bar.
Cuts land on the soundtrack's beat; calm reels use crossfades, hype reels use hard cuts.

Usage: python3 pure.py [key ...]   (default: all)
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reel_maker import BROLL, FPS, H, HERE, W, read_frames  # noqa: E402
from music import soundtrack  # noqa: E402  original, copyright-free tracks

E = 0.9  # epic drum interval
REELS = {
    "updere": {  # same edit as the old 47, now text-free
        "out": "47-life-is-better-up-here", "music": "cinematic", "fade": 0.0,
        "segs": [("sky/5.mp4", 10.0, 3 * E), ("sky/3.mp4", 0.0, 2 * E), ("para/4.mp4", 3.0, 2 * E),
                 ("bungee/1.mp4", 13.0, 2 * E), ("sky/5.mp4", 40.0, 2 * E), ("para/2.mp4", 2.0, 2 * E),
                 ("cliff/3.mp4", 2.0, 2 * E), ("sky/4.mp4", 6.0, 2 * E), ("para/1.mp4", 1.0, 2 * E),
                 ("sky/2.mp4", 3.0, 2 * E), ("para/3.mp4", 6.0, 2 * E), ("sky/5.mp4", 60.0, 3 * E)],
        "caption": "Life is better up here ☁️🪂 Would you jump? 👇",
        "hashtags": ["#skydiving", "#paragliding", "#freefall", "#adrenaline", "#extremesports", "#shorts"],
        "credits": ["Sarowar Hussain", "Djimmer Koster", "Andrius Stakionis", "Muhammed siyad", "Pavel Danilyuk",
                    "Stephan Leuzinger", "Maryna Pryvalova", "NQPPresents", "lemapuche breton", "Logan Voss"],
    },
    "cloudsea": {  # calm scenic loop: ridge above a sea of clouds
        "out": "48-above-the-sea-of-clouds", "music": "ambient", "fade": 0.6,
        "segs": [("hike/4.mp4", 4.0, 4.0), ("sky/5.mp4", 15.0, 3.5), ("hike/2.mp4", 3.0, 3.5),
                 ("hike/3.mp4", 9.5, 3.5), ("hike/4.mp4", 11.0, 3.5)],
        "caption": "Above the sea of clouds ☁️⛰️ Would you hike here? 👇",
        "hashtags": ["#seaofclouds", "#mountains", "#hiking", "#sunrise", "#nature", "#shorts"],
        "credits": ["Nur Rochmah", "Zakhar Vozhdaienko", "Mikita Yo", "Hera Permata S", "Sarowar Hussain"],
    },
    "golden": {  # calm golden-hour loop: sunrise summits and sunset jumps
        "out": "49-golden-hour", "music": "ambient", "fade": 0.6,
        "segs": [("hike/3.mp4", 12.0, 4.0), ("hike/1.mp4", 2.0, 3.5), ("cliff/4.mp4", 0.0, 3.5),
                 ("sky/4.mp4", 7.0, 3.5), ("hike/3.mp4", 1.0, 3.5)],
        "caption": "Golden hour hits different up here 🌅 Sunrise or sunset? 👇",
        "hashtags": ["#goldenhour", "#sunrise", "#sunset", "#mountains", "#nature", "#shorts"],
        "credits": ["Nur Rochmah", "Zakhar Vozhdaienko", "Mikita Yo", "Mustafa JDHAN", "Muhammed siyad"],
    },
    "campnight": {  # cosy night camp: tent glow, fire, cooking
        "out": "50-night-under-the-stars", "music": "chill", "fade": 0.6,
        "segs": [("camp/1.mp4", 1.0, 3.5), ("camp/3.mp4", 2.0, 3.5), ("camp/4.mp4", 1.0, 3.5),
                 ("camp/2.mp4", 1.0, 3.5), ("camp/3.mp4", 8.0, 3.5)],
        "caption": "This is what peace looks like 🏕️🔥 Would you sleep out here?",
        "hashtags": ["#camping", "#campfire", "#outdoors", "#nature", "#relax", "#shorts"],
        "credits": ["Pexels creators"],
    },
}


def render(key):
    cfg = REELS[key]
    segs, fade = cfg["segs"], cfg["fade"]
    total = sum(s[2] for s in segs) - fade * (len(segs) - 1)
    cuts, acc = [], 0.0
    for s in segs[:-1]:
        acc += s[2] - fade
        cuts.append(acc)
    out = os.path.join(HERE, "output", cfg["out"] + ".mp4")
    wav = out + ".wav"
    soundtrack(wav, total, cuts, cfg["music"])
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out,
    ], stdin=subprocess.PIPE)

    def frame(frames, k, n, hard):
        img = Image.frombytes("RGB", (W, H), frames[min(k, len(frames) - 1)])
        lt = k / n
        z = 1.0 + 0.06 * lt + (0.04 * max(0, 1 - k / 6) if hard else 0)  # slow push-in (+ punch on hard cuts)
        cw, ch = W / z, H / z
        return np.asarray(img.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2)),
                          dtype=np.float32)

    nf = int(round(fade * FPS))
    tail = None  # last nf frames of the previous segment, for crossfading
    for si, (path, start, dur) in enumerate(segs):
        frames = read_frames(os.path.join(BROLL, path), start, dur + 0.1)
        n = int(round(dur * FPS))
        imgs = [frame(frames, k, n, si > 0 and not fade) for k in range(n)]
        if tail is not None:
            for j in range(nf):
                a = (j + 1) / (nf + 1)
                imgs[j] = tail[j] * (1 - a) + imgs[j] * a
        body = imgs if si == len(segs) - 1 else imgs[:n - nf]
        for im in body:
            ff.stdin.write(im.astype(np.uint8).tobytes())
        tail = imgs[n - nf:] if nf else None
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    with open(os.path.join(HERE, "output", cfg["out"] + ".txt"), "w") as f:
        f.write(cfg["caption"] + "\n\n" + " ".join(cfg["hashtags"]) + "\n\nFootage: " + ", ".join(cfg["credits"])
                + " via Pexels (pexels.com)\nMusic: original composition (copyright-free)\n")
    print(f"✓ {out} ({total:.1f}s)")


if __name__ == "__main__":
    for k in (sys.argv[1:] or list(REELS)):
        render(k)
