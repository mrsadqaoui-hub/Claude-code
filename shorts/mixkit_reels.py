"""Real-footage reels from free Mixkit stock (Mixkit Stock Video Free License: commercial use, no attribution needed).

    python3 mixkit_reels.py [key ...]

Clips live in assets/broll/mixkit/<id>.mp4 (1080p, landscape). Each segment is cropped to 9:16 with a
crop window that pans from cx0 to cx1 (fraction of the width) to follow the subject, given a gentle
colour lift, and joined with crossfades (calm) or hard cuts on the beat (energy). No on-screen text.
Music: original tracks from music.py.
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from music import energy_track, soundtrack  # noqa: E402
from reel_maker import HERE  # noqa: E402

SRC = os.environ.get("MIXKIT_SRC", os.path.join(HERE, "assets", "broll", "mixkit"))

# segments: (clip id, start s, duration s, crop centre at start, crop centre at end)
REELS = {
    "coast": {
        "out": "55-flying-the-coast", "music": "energy", "fade": 0.0,
        "segs": [(11897, 2.4, 3.2, 0.42, 0.5), (12994, 2.0, 3.0, 0.52, 0.62), (11897, 6.0, 2.8, 0.48, 0.52),
                 (4647, 0.5, 3.0, 0.52, 0.6), (11899, 8.0, 3.0, 0.5, 0.52), (12994, 7.2, 3.6, 0.55, 0.62)],
        "caption": "Flying where the cliffs meet the sea 🪂🌊 Would you try it?",
        "hashtags": ["#paragliding", "#coast", "#travel", "#adrenaline", "#nature", "#shorts"],
    },
    "falls": {
        "out": "56-hidden-waterfalls", "music": "ambient", "fade": 0.6,
        "segs": [(49337, 1.0, 4.0, 0.5, 0.5), (48006, 1.0, 3.5, 0.38, 0.42), (11060, 2.0, 3.5, 0.45, 0.55),
                 (11185, 3.0, 3.5, 0.3, 0.35), (50566, 2.0, 3.6, 0.42, 0.42)],
        "caption": "Which waterfall would you swim under? 💦🌿",
        "hashtags": ["#waterfall", "#nature", "#paradise", "#travel", "#relaxing", "#shorts"],
    },
    "ocean": {
        "out": "57-ride-the-ocean", "music": "energy", "fade": 0.0,
        "segs": [(49217, 0.0, 3.2, 0.34, 0.5), (36833, 3.0, 3.6, 0.5, 0.62), (36924, 18.0, 3.4, 0.4, 0.5),
                 (49217, 7.0, 3.0, 0.45, 0.6), (38901, 2.0, 3.8, 0.55, 0.55)],
        "caption": "Born to ride the ocean 🏄‍♂️🌅 Surf or kitesurf?",
        "hashtags": ["#surfing", "#kitesurfing", "#ocean", "#waves", "#sunset", "#shorts"],
    },
    "railway": {
        "out": "58-mountain-railway", "music": "ambient", "fade": 0.6,
        "segs": [(48925, 0.0, 6.0, 0.3, 0.55), (3024, 1.0, 4.0, 0.5, 0.6), (48925, 14.0, 4.0, 0.45, 0.55),
                 (48925, 28.0, 4.0, 0.4, 0.6)],
        "caption": "The most beautiful train ride in the mountains 🚞🏔️ Would you take it?",
        "hashtags": ["#train", "#alps", "#mountains", "#travel", "#nature", "#shorts"],
    },
    "luxury": {
        "out": "59-real-luxuries", "music": "chill", "fade": 0.25,
        "track": ("998.mp3", 2.0, '"Hooligans" from Mixkit (mixkit.co, free license)'),
        "segs": [(47311, 2.0, 2.6, 0.24, 0.27), (45723, 1.0, 2.4, 0.45, 0.5), (4122, 1.0, 2.8, 0.3, 0.72),
                 (2771, 1.0, 2.4, 0.42, 0.42), (43169, 0.5, 2.3, 0.55, 0.58), (9993, 2.0, 2.6, 0.5, 0.62),
                 (15814, 0.0, 2.6, 0.2, 0.32), (47818, 5.0, 3.2, 0.36, 0.38)],
        "caption": "\"I wanna be rich\" 🔥⛺ The real luxuries of life.",
        "hashtags": ["#camping", "#campfire", "#outdoors", "#vanlife", "#nature", "#shorts"],
    },
}


def render(key):
    cfg = REELS[key]
    segs, fade = cfg["segs"], cfg["fade"]
    total = sum(s[2] for s in segs) - fade * (len(segs) - 1)
    cuts, acc = [], 0.0
    for s in segs[:-1]:
        acc += s[2] - fade
        cuts.append(round(acc, 3))
    out = os.path.join(HERE, "output", cfg["out"] + ".mp4")
    wav = out + ".wav"
    track = cfg.get("track")  # (file in assets/music, start s, credit): free Mixkit music instead of our own
    if track:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(track[1]), "-t", str(total),
                        "-i", os.path.join(HERE, "assets", "music", track[0]), "-af",
                        f"afade=t=in:d=0.3,afade=t=out:st={total - 1.5:.2f}:d=1.5,loudnorm=I=-14:TP=-1.5:LRA=11",
                        "-ar", "44100", wav], check=True)
    elif cfg["music"] == "energy":
        energy_track(wav, total, cuts[1:], cuts[0])        # the drop lands on the first cut
    else:
        soundtrack(wav, total, cuts, cfg["music"], seed=hash(key) % 97)

    args, chains = ["ffmpeg", "-y", "-loglevel", "error"], []
    for i, (cid, st, du, c0, c1) in enumerate(segs):
        args += ["-ss", str(st), "-t", str(du + 0.05), "-i", os.path.join(SRC, f"{cid}.mp4")]
        x = f"(iw-ow)*min(1\\,max(0\\,({c0}+({c1}-{c0})*t/{du})-0.28125*ih/iw)/(1-0.5625*ih/iw))"
        chains.append(f"[{i}:v]fps=30,crop=w=ih*9/16:h=ih:x='{x}':y=0,scale=1080:1920:flags=lanczos,setsar=1,"
                      f"eq=saturation=1.18:contrast=1.06,unsharp=5:5:0.7:5:5:0.0,trim=0:{du},setpts=PTS-STARTPTS[v{i}]")
    if fade:
        prev, off = "v0", 0.0
        for i in range(1, len(segs)):
            off += segs[i - 1][2] - fade
            chains.append(f"[{prev}][v{i}]xfade=transition=fade:duration={fade}:offset={off:.3f}[x{i}]")
            prev = f"x{i}"
        vout = prev
    else:
        chains.append("".join(f"[v{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0[vc]")
        vout = "vc"
    args += ["-i", wav, "-filter_complex", ";".join(chains), "-map", f"[{vout}]", "-map", f"{len(segs)}:a",
             "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out]
    subprocess.run(args, check=True)
    os.remove(wav)
    with open(os.path.join(HERE, "output", cfg["out"] + ".txt"), "w") as f:
        f.write(cfg["caption"] + "\n\n" + " ".join(cfg["hashtags"])
                + "\n\nFootage: Mixkit (mixkit.co). Music: "
                + (track[2] if track else "original composition (copyright-free)") + "\n")
    print(f"✓ {out} ({total:.1f}s)")


if __name__ == "__main__":
    for k in (sys.argv[1:] or list(REELS)):
        render(k)
