#!/usr/bin/env python3
""""Me: I wanna try… / Bro: try what? → everything." fast-cut sports montage,
built from the free Pexels clips already used by reel_maker.py.

Usage: python3 montage.py
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate import FONT_BLACK, FONT_BOLD, ease_back, emoji_img, font, make_audio, paste_center, pill, text_block  # noqa: E402
from reel_maker import BROLL, FPS, H, HERE, W, read_frames  # noqa: E402

BEAT = 60 / 112  # make_audio's tempo; cuts land every 2 beats
CUT = 2 * BEAT
HOOK_CLIP = ("cliff/1.mp4", 1.6, 4 * BEAT * 1.75)       # man on the edge → jumps
CLIPS = [  # (file, start) best action moments, one beat-pair each
    ("bungee/1.mp4", 13.6), ("sky/3.mp4", 1.0), ("surf/1.mp4", 4.2), ("para/3.mp4", 7.0),
    ("moto/1.mp4", 4.6), ("snow/1.mp4", 5.0), ("dive/1.mp4", 1.5), ("bike/3.mp4", 6.0),
    ("raft/1.mp4", 1.8), ("hike/3.mp4", 13.2), ("parkour/2.mp4", 1.6), ("bball/2.mp4", 1.6),
    ("climb/1.mp4", 4.0), ("skate/1.mp4", 13.9), ("box/1.mp4", 3.0), ("camp/3.mp4", 3.0),
    ("tennis/1.mp4", 2.6),
]
END_CLIP = ("cliff/4.mp4", 0.6, 3.0)                    # sunset jump + question
OUT = os.path.join(HERE, "output", "38-i-wanna-try-everything.mp4")
CREDITS = ["Alejandro De Roa", "lemapuche breton", "Djimmer Koster", "Daniel Torobekov", "Maryna Pryvalova",
           "Alfredo Pasta", "Alex Moliski", "JUN HO LEE", "Juan Camilo Trujillo Botero", "DIAH MEILANI",
           "Zakhar Vozhdaienko", "cottonbro studio", "Moon", "Themba Mtegha", "Annushka Ahuja", "setengah lima sore"]


def main():
    segs = [(HOOK_CLIP[0], HOOK_CLIP[1], HOOK_CLIP[2])] + [(f, s, CUT) for f, s in CLIPS] + [END_CLIP]
    total = sum(s[2] for s in segs)
    cuts, acc = [], 0.0
    for s in segs:
        cuts.append(acc)
        acc += s[2]
    wav = OUT + ".wav"
    make_audio(wav, total, cuts, 7)

    me = text_block("Me: I wanna try", 86, (255, 255, 255), W - 160, path=FONT_BOLD, stroke=6)
    bro = text_block("Bro: try what?", 86, (255, 255, 255), W - 160, path=FONT_BOLD, stroke=6)
    everything = text_block("everything.", 140, (255, 255, 255), W - 120, stroke=8)
    cta = text_block("What would you try first?", 92, (255, 230, 90), W - 140, stroke=6)
    cta2 = pill("Follow for more", font(FONT_BLACK, 50), (20, 20, 20), (255, 230, 90, 255))
    point = emoji_img("👇", 120)

    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT,
    ], stdin=subprocess.PIPE)
    t0 = 0.0
    for si, (path, start, dur) in enumerate(segs):
        frames = read_frames(os.path.join(BROLL, path), start, dur + 0.1)
        nf = int(round(dur * FPS))
        for k in range(nf):
            img = Image.frombytes("RGB", (W, H), frames[min(k, len(frames) - 1)])
            lt, t = k / FPS, t0 + k / FPS
            z = 1.0 + 0.06 * (lt / dur) + (0.05 * max(0, 1 - lt / 0.15) if si else 0)  # push-in + punch on each cut
            cw, ch = W / z, H / z
            img = img.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2)).convert("RGBA")
            if si and lt < 0.06:
                img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 150)))
            if si == 0:
                paste_center(img, me, W / 2, 430, 0.9 + 0.1 * ease_back(lt / 0.3), min(1, lt / 0.15))
                if lt > 1.5:
                    paste_center(img, bro, W / 2, 430 + me.height, 0.9 + 0.1 * ease_back((lt - 1.5) / 0.3), 1)
            elif si < len(segs) - 1:
                pop = 1.15 - 0.15 * ease_back(min(1, (t - cuts[1]) / 0.3)) if t - cuts[1] < 0.3 else 1.0
                paste_center(img, everything, W / 2, 470, pop, 1)
            else:
                paste_center(img, cta, W / 2, 420, 0.8 + 0.2 * ease_back(lt / 0.4), min(1, lt / 0.2))
                paste_center(img, cta2, W / 2, 420 + cta.height / 2 + 60, ease_back((lt - 0.3) / 0.4), 1 if lt > 0.3 else 0)
                paste_center(img, point, W / 2, 720, ease_back((lt - 0.6) / 0.3), 1 if lt > 0.6 else 0)
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((60, 120, W - 60, 132), radius=6, fill=(255, 255, 255, 90))
            d.rounded_rectangle((60, 120, 60 + (W - 120) * t / total, 132), radius=6, fill=(255, 230, 90, 255))
            ff.stdin.write(img.convert("RGB").tobytes())
        t0 += dur
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    with open(os.path.splitext(OUT)[0] + ".txt", "w") as f:
        f.write("Me: I wanna try… Bro: try what? EVERYTHING. 🌍🔥 What would you try first? 👇\n\n"
                "#bucketlist #adventure #extremesports #sports #adrenaline #sendit #shorts\n\n"
                "Footage: " + ", ".join(CREDITS) + " via Pexels (pexels.com)\n")
    print(f"✓ {OUT} ({total:.1f}s)")


if __name__ == "__main__":
    main()
