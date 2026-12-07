#!/usr/bin/env python3
"""Meme-format sports reels built from the free Pexels clips we already have:
an optional dialogue hook on the first clip, a caption that stays on screen,
beat-synced cuts with flash + zoom punch, and an end question.

Usage: python3 memes.py [key ...]   (default: all)
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate import FONT_BLACK, FONT_BOLD, ease_back, font, make_audio, paste_center, pill, text_block  # noqa: E402
from reel_maker import BROLL, FPS, H, HERE, W, read_frames  # noqa: E402

B = 60 / 112  # beat length of make_audio's loop

MEMES = {
    "howhard": {
        "out": "42-how-hard-can-it-be",
        "top": "POV: you said \"how hard can it be?\"",
        "clips": [("snow/2.mp4", 5.6, 4 * B), ("surf/2.mp4", 4.5, 4 * B), ("parkour/1.mp4", 0.8, 4 * B),
                  ("climb/2.mp4", 2.5, 4 * B), ("box/2.mp4", 2.0, 4 * B), ("bball/2.mp4", 0.6, 4 * B)],
        "end": ("snow/2.mp4", 6.4, 5 * B),
        "cta": "Which one would you fail first?",
        "caption": "POV: you said \"how hard can it be?\" 😂 Which one would you fail first? 👇",
        "hashtags": ["#sportsfails", "#funny", "#pov", "#extremesports", "#relatable", "#shorts"],
        "credits": ["Ahmed", "Trippy Clicker", "Manish Jain", "Katya Wolf", "Julia Larson", "cottonbro studio"],
    },
    "therapist": {
        "out": "43-therapist-how-do-you-relax",
        "dialogue": ["Therapist: and what do you do to relax?", "Me:"],
        "intro": ("camp/1.mp4", 3.0, 6 * B),
        "top": "Me:",
        "clips": [("bungee/1.mp4", 13.4, 3 * B), ("cliff/1.mp4", 3.6, 3 * B), ("moto/1.mp4", 4.4, 3 * B),
                  ("sky/3.mp4", 0.5, 3 * B), ("raft/1.mp4", 3.6, 3 * B), ("zip/2.mp4", 3.0, 3 * B)],
        "end": ("cliff/4.mp4", 0.6, 5 * B),
        "cta": "Tag your adrenaline junkie friend",
        "caption": "Therapist: and what do you do to relax? Me: 😅 Tag your adrenaline junkie friend 👇",
        "hashtags": ["#adrenaline", "#extremesports", "#funny", "#relatable", "#sendit", "#shorts"],
        "credits": ["cottonbro studio", "lemapuche breton", "Alejandro De Roa", "Alfredo Pasta", "Djimmer Koster",
                    "DIAH MEILANI", "Kaan Bugra Goksin"],
    },
    "rate": {
        "out": "44-rate-this-1-to-10",
        "top": "Rate this from 1 to 10",
        "clips": [("zip/2.mp4", 2.0, 6 * B), ("bungee/1.mp4", 13.0, 5 * B), ("cliff/2.mp4", 2.0, 5 * B),
                  ("climb/1.mp4", 3.0, 5 * B)],
        "end": ("bungee/3.mp4", 5.0, 5 * B),
        "cta": "Comment your number",
        "caption": "Rate this from 1 to 10 😳 Comment your number 👇",
        "hashtags": ["#heights", "#scary", "#adrenaline", "#extremesports", "#ratethis", "#shorts"],
        "credits": ["Kaan Bugra Goksin", "lemapuche breton", "Mustafa JDHAN", "Moon", "Muhamad Arif Ikhwani"],
    },
    "gofirst": {
        "out": "45-friend-made-you-go-first",
        "top": "POV: your friend convinced you to go first",
        "clips": [("cliff/1.mp4", 0.8, 10 * B), ("bungee/2.mp4", 9.5, 5 * B), ("zip/2.mp4", 9.0, 5 * B)],
        "end": ("cliff/1.mp4", 6.3, 4 * B),
        "cta": "Tag the friend who'd make you go first",
        "caption": "POV: your friend convinced you to go first 😭 Tag the friend who'd do this to you 👇",
        "hashtags": ["#pov", "#friends", "#cliffjumping", "#bungee", "#funny", "#shorts"],
        "credits": ["Alejandro De Roa", "lemapuche breton", "Kaan Bugra Goksin"],
    },
    "money": {
        "out": "46-would-you-do-this-for-1000",
        "top": "Would you do this for $1,000?",
        "clips": [("bungee/3.mp4", 5.0, 5 * B), ("zip/2.mp4", 10.0, 5 * B), ("cliff/4.mp4", 0.3, 5 * B),
                  ("sky/1.mp4", 26.0, 5 * B)],
        "end": ("climb/1.mp4", 3.0, 5 * B),
        "cta": "Yes or no? Comment below",
        "caption": "Would you do this for $1,000? 💰😳 Yes or no? 👇",
        "hashtags": ["#wouldyou", "#challenge", "#extremesports", "#adrenaline", "#heights", "#shorts"],
        "credits": ["Muhamad Arif Ikhwani", "Kaan Bugra Goksin", "Alejandro De Roa", "Andrius Stakionis", "Moon"],
    },
}


def render(key):
    cfg = MEMES[key]
    segs = ([cfg["intro"]] if "intro" in cfg else []) + cfg["clips"] + [cfg["end"]]
    total = sum(s[2] for s in segs)
    cuts, acc = [], 0.0
    for s in segs:
        cuts.append(acc)
        acc += s[2]
    out = os.path.join(HERE, "output", cfg["out"] + ".mp4")
    wav = out + ".wav"
    make_audio(wav, total, cuts, hash(key) % 97)
    top = text_block(cfg["top"], 84 if len(cfg["top"]) > 12 else 130, (255, 255, 255), W - 140, path=FONT_BLACK, stroke=7)
    dlg = [text_block(t, 78, (255, 255, 255), W - 160, path=FONT_BOLD, stroke=6) for t in cfg.get("dialogue", [])]
    cta = text_block(cfg["cta"], 86, (255, 230, 90), W - 140, stroke=6)
    cta2 = pill("Follow for more", font(FONT_BLACK, 50), (20, 20, 20), (255, 230, 90, 255))
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out,
    ], stdin=subprocess.PIPE)
    t0 = 0.0
    has_intro = "intro" in cfg
    for si, (path, start, dur) in enumerate(segs):
        frames = read_frames(os.path.join(BROLL, path), start, dur + 0.1)
        last = si == len(segs) - 1
        for k in range(int(round(dur * FPS))):
            img = Image.frombytes("RGB", (W, H), frames[min(k, len(frames) - 1)])
            lt, t = k / FPS, t0 + k / FPS
            z = 1.0 + 0.06 * (lt / dur) + (0.05 * max(0, 1 - lt / 0.15) if si else 0)
            cw, ch = W / z, H / z
            img = img.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2)).convert("RGBA")
            if si and lt < 0.06:
                img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 140)))
            if has_intro and si == 0:  # dialogue setup
                paste_center(img, dlg[0], W / 2, 430, 0.9 + 0.1 * ease_back(lt / 0.3), min(1, lt / 0.15))
                if lt > dur * 0.55:
                    paste_center(img, dlg[1], W / 2, 430 + dlg[0].height / 2 + 70, ease_back((lt - dur * 0.55) / 0.3), 1)
            elif last:
                paste_center(img, cta, W / 2, 430, 0.8 + 0.2 * ease_back(lt / 0.4), min(1, lt / 0.2))
                paste_center(img, cta2, W / 2, 430 + cta.height / 2 + 60, ease_back((lt - 0.3) / 0.4), 1 if lt > 0.3 else 0)
            else:
                first = (si == 1) if has_intro else (si == 0)
                pop = 1.15 - 0.15 * ease_back(min(1, lt / 0.3)) if first and lt < 0.3 else 1.0
                paste_center(img, top, W / 2, 440, pop, 1)
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((60, 120, W - 60, 132), radius=6, fill=(255, 255, 255, 90))
            d.rounded_rectangle((60, 120, 60 + (W - 120) * t / total, 132), radius=6, fill=(255, 230, 90, 255))
            ff.stdin.write(img.convert("RGB").tobytes())
        t0 += dur
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    with open(os.path.join(HERE, "output", cfg["out"] + ".txt"), "w") as f:
        f.write(cfg["caption"] + "\n\n" + " ".join(cfg["hashtags"]) + "\n\nFootage: " + ", ".join(cfg["credits"])
                + " via Pexels (pexels.com)\n")
    print(f"✓ {out} ({total:.1f}s)")


if __name__ == "__main__":
    for k in (sys.argv[1:] or list(MEMES)):
        render(k)
