#!/usr/bin/env python3
"""Edit free stock clips (Pexels, credited in the description) into vertical reels:
best moments, slow push-in, flash cuts, hook + captions + CTA, generated soundtrack.

Usage: python3 reel_maker.py [skate|camp|sky ...]   (default: all)
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate import FONT_BLACK, FONT_BOLD, ease_back, ease_out, font, make_audio, paste_center, pill, text_block  # noqa: E402

W, H, FPS, SR = 1080, 1920, 30, 44100
HERE = os.path.dirname(os.path.abspath(__file__))
BROLL = os.path.join(HERE, "assets", "broll")

REELS = {
    "skate": {
        "out": "20-skate-journey",
        "hook": "Every skater's journey",
        "music": "hype",
        "segments": [
            ("skate/2.mp4", 2.0, 2.8, "Day 1: scared to even stand on it"),
            ("skate/4.mp4", 1.0, 3.2, "Day 30: finally rolling"),
            ("skate/3.mp4", 4.0, 3.6, "Day 200: first real trick"),
            ("skate/1.mp4", 12.5, 4.4, "Day 365: golden hour sessions"),
        ],
        "cta": "What day are you on?",
        "caption": "Every skater's journey 🛹 What day are you on? 👇",
        "hashtags": ["#skateboarding", "#skate", "#skater", "#goldenhour", "#sk8", "#shorts"],
        "credits": ["Ivan S", "Antoni Shkraba", "Themba Mtegha"],
    },
    "camp": {
        "out": "21-camping-escape",
        "hook": "POV: you finally escaped the city for the weekend",
        "music": "chill",
        "segments": [
            ("camp/1.mp4", 3.0, 4.0, "No signal."),
            ("camp/3.mp4", 2.0, 4.0, "Just friends and a fire."),
            ("camp/4.mp4", 3.0, 4.0, "Dinner under the stars."),
            ("camp/2.mp4", 5.0, 4.0, "Best sleep of your life."),
        ],
        "cta": "Would you camp here?",
        "caption": "POV: you finally escaped the city 🏕️ Would you camp here? 👇",
        "hashtags": ["#camping", "#campfire", "#outdoors", "#nature", "#cozy", "#shorts"],
        "credits": ["cottonbro studio", "setengah lima sore", "shi wshi"],
    },
    "sky": {
        "out": "22-would-you-skydive",
        "hook": "Would you do this?",
        "music": "epic",
        "segments": [
            ("sky/5.mp4", 10.0, 3.2, "4,000 metres up…"),
            ("sky/5.mp4", 40.0, 3.4, "Then about 60 seconds of freefall at 200 km/h"),
            ("sky/3.mp4", 0.0, 4.0, "Until the parachute opens around 1,500 m"),
            ("sky/1.mp4", 26.0, 3.5, "…and you float down over the city"),
            ("sky/4.mp4", 8.5, 4.4, "…and land like this."),
        ],
        "cta": "Would you jump? Yes or no",
        "caption": "Would you skydive? 🪂 Yes or no 👇",
        "hashtags": ["#skydiving", "#skydive", "#adrenaline", "#extremesports", "#bucketlist", "#shorts"],
        "credits": ["Sarowar Hussain", "Djimmer Koster", "Andrius Stakionis", "Muhammed siyad"],
    },
    "surf": {
        "out": "23-would-you-surf-this",
        "hook": "Would you surf this?",
        "music": "epic",
        "segments": [
            ("surf/1.mp4", 3.0, 4.0, "This wave? Small."),
            ("surf/2.mp4", 3.0, 4.2, "The biggest wave ever surfed was about 26 metres tall"),
            ("surf/3.mp4", 4.0, 4.0, "That's taller than an 8-storey building"),
            ("surf/1.mp4", 11.0, 4.4, "Surfers paddle INTO waves like this"),
        ],
        "cta": "Would you paddle out?",
        "caption": "Would you surf this? 🌊 The biggest wave ever surfed was about 26 m tall 🤯 Would you paddle out? 👇",
        "hashtags": ["#surfing", "#bigwave", "#ocean", "#surf", "#extremesports", "#shorts"],
        "credits": ["Daniel Torobekov", "Trippy Clicker", "Mario Krimer"],
    },
    "snow": {
        "out": "24-learning-to-snowboard",
        "hook": "Learning to snowboard be like",
        "music": "hype",
        "segments": [
            ("snow/4.mp4", 1.0, 3.2, "Day 1: standing up is a win"),
            ("snow/2.mp4", 4.8, 3.8, "Day 2: gravity wins"),
            ("snow/3.mp4", 2.0, 3.8, "Day 10: finally carving"),
            ("snow/1.mp4", 4.0, 5.0, "Day 50: powder days hit different"),
        ],
        "cta": "Ski or snowboard?",
        "caption": "Learning to snowboard be like 🏂 Ski or snowboard? 👇",
        "hashtags": ["#snowboarding", "#snowboard", "#ski", "#winter", "#mountains", "#shorts"],
        "credits": ["Darina Belonogova", "Ahmed", "Marsel Sharipov", "Alex Moliski"],
    },
    "bike": {
        "out": "25-pov-mountain-biking",
        "hook": "POV: mountain biking",
        "music": "hype",
        "segments": [
            ("bike/3.mp4", 5.0, 3.6, "The trail gets steeper..."),
            ("bike/4.mp4", 10.0, 3.6, "...and steeper"),
            ("bike/2.mp4", 2.0, 3.6, "Dust, roots, zero regrets"),
            ("bike/1.mp4", 10.0, 4.4, "Best way to spend a Sunday"),
        ],
        "cta": "Would you ride this trail?",
        "caption": "POV: mountain biking 🚵 Would you ride this trail? 👇",
        "hashtags": ["#mtb", "#mountainbike", "#mountainbiking", "#pov", "#trail", "#shorts"],
        "credits": ["Juan Camilo Trujillo Botero", "Alex Moliski"],
    },
    "dive": {
        "out": "26-coral-reef-dive",
        "hook": "The ocean's best-kept secret",
        "music": "chill",
        "segments": [
            ("dive/1.mp4", 1.0, 4.0, "Imagine floating here..."),
            ("dive/3.mp4", 1.0, 4.2, "Coral reefs cover less than 1% of the ocean floor..."),
            ("dive/4.mp4", 2.0, 4.2, "...but around 25% of all sea life lives on them"),
            ("dive/2.mp4", 2.0, 4.4, "And most people never see one"),
        ],
        "cta": "Would you dive here?",
        "caption": "The ocean's best-kept secret 🐠 Would you dive here? 👇",
        "hashtags": ["#scubadiving", "#coralreef", "#ocean", "#underwater", "#diving", "#shorts"],
        "credits": ["JUN HO LEE"],
    },
    "climb": {
        "out": "27-how-high-would-you-climb",
        "hook": "How high would you go?",
        "music": "epic",
        "segments": [
            ("climb/1.mp4", 3.0, 4.0, "One wrong move..."),
            ("climb/2.mp4", 2.0, 4.0, "Every hold counts"),
            ("climb/3.mp4", 1.0, 3.6, "Strength. Focus. Nerves of steel."),
            ("climb/1.mp4", 20.0, 4.4, "And the view at the top? Worth it."),
        ],
        "cta": "Would you climb this?",
        "caption": "How high would you go? 🧗 Would you climb this? 👇",
        "hashtags": ["#climbing", "#rockclimbing", "#adventure", "#outdoors", "#extremesports", "#shorts"],
        "credits": ["Moon", "Katya Wolf", "cami"],
    },
    "hike": {
        "out": "28-3am-sunrise-hike",
        "hook": "Is a 3am alarm worth it?",
        "music": "epic",
        "segments": [
            ("hike/1.mp4", 2.0, 3.8, "3am alarm. Freezing cold."),
            ("hike/3.mp4", 1.0, 3.8, "Hours of climbing in the dark..."),
            ("hike/3.mp4", 12.0, 4.0, "...for this moment."),
            ("hike/2.mp4", 4.0, 3.6, "Worth it."),
            ("hike/4.mp4", 3.0, 3.8, "Every. Single. Time."),
        ],
        "cta": "Would you wake up at 3am for this?",
        "caption": "Is a 3am alarm worth it for this sunrise? 🌄 Would you? 👇",
        "hashtags": ["#hiking", "#sunrise", "#mountains", "#adventure", "#nature", "#shorts"],
        "credits": ["Nur Rochmah", "Zakhar Vozhdaienko", "Mikita Yo", "Hera Permata S"],
    },
    "bungee": {
        "out": "29-would-you-bungee",
        "hook": "Would you jump?",
        "music": "epic",
        "segments": [
            ("bungee/1.mp4", 12.0, 4.4, "POV: your friend just jumped"),
            ("bungee/2.mp4", 10.0, 4.2, "The cord stretches... and snaps back"),
            ("bungee/3.mp4", 5.0, 4.2, "The highest commercial bungee jump is 233 m (Macau Tower)"),
            ("bungee/3.mp4", 14.0, 3.6, "Upside down. Heart pounding."),
            ("bungee/4.mp4", 4.0, 4.2, "Or would you rather fly?"),
        ],
        "cta": "Bungee or paragliding?",
        "caption": "Would you jump? 😱 The highest commercial bungee jump is 233 m. Bungee or paragliding? 👇",
        "hashtags": ["#bungeejumping", "#bungee", "#paragliding", "#adrenaline", "#extremesports", "#shorts"],
        "credits": ["lemapuche breton", "Muhamad Arif Ikhwani", "Turgut Gul"],
    },
    "cliff": {
        "out": "30-would-you-jump-from-here",
        "hook": "Would you jump from here?",
        "music": "epic",
        "segments": [
            ("cliff/1.mp4", 0.5, 3.4, "POV: standing on the edge"),
            ("cliff/1.mp4", 3.9, 4.0, "3... 2... 1..."),
            ("cliff/4.mp4", 0.3, 4.0, "Sunset jumps hit different"),
            ("cliff/2.mp4", 2.0, 4.4, "Pro cliff divers jump from 27 m and hit the water at about 85 km/h"),
            ("cliff/3.mp4", 3.0, 4.0, "Crystal clear water below"),
        ],
        "cta": "How high would you go?",
        "caption": "Would you jump from here? 🌊 Pro cliff divers jump from 27 m! How high would you go? 👇",
        "hashtags": ["#cliffjumping", "#cliffdiving", "#adrenaline", "#summer", "#extremesports", "#shorts"],
        "credits": ["Alejandro De Roa", "Mustafa JDHAN", "Logan Voss"],
    },
    "para": {
        "out": "31-would-you-paraglide",
        "hook": "No engine. Just wind.",
        "music": "epic",
        "segments": [
            ("para/4.mp4", 5.0, 4.0, "Run... and the ground disappears"),
            ("para/2.mp4", 1.5, 4.0, "Then you're flying over the mountains"),
            ("para/3.mp4", 6.0, 4.4, "Paragliders can stay up for hours riding rising warm air"),
            ("para/1.mp4", 3.0, 4.0, "Just you, the sky and a wing"),
            ("para/4.mp4", 40.0, 4.0, "Peaceful... until you look down"),
        ],
        "cta": "Would you try paragliding?",
        "caption": "No engine. Just wind. 🪂 Would you try paragliding? 👇",
        "hashtags": ["#paragliding", "#flying", "#mountains", "#adventure", "#bucketlist", "#shorts"],
        "credits": ["Pavel Danilyuk", "Stephan Leuzinger", "Maryna Pryvalova", "NQPPresents"],
    },
    "raft": {
        "out": "32-white-water-rafting",
        "hook": "Rafting be like",
        "music": "hype",
        "segments": [
            ("raft/1.mp4", 0.3, 3.5, "When the guide says \"hold on\""),
            ("raft/1.mp4", 3.8, 3.0, "...and the river drops"),
            ("raft/3.mp4", 2.0, 4.0, "PADDLE! PADDLE!"),
            ("raft/4.mp4", 1.0, 4.0, "Rapids are graded from Class I to Class VI"),
            ("raft/2.mp4", 25.0, 4.0, "Soaked, shaking, smiling"),
        ],
        "cta": "Would you go rafting?",
        "caption": "Rafting be like 🌊🚣 Would you go? 👇",
        "hashtags": ["#rafting", "#whitewater", "#adventure", "#river", "#extremesports", "#shorts"],
        "credits": ["DIAH MEILANI", "sajhad", "satyendra rathore"],
    },
    "bball": {
        "out": "33-could-you-dunk",
        "hook": "Could you do this?",
        "music": "hype",
        "segments": [
            ("bball/1.mp4", 4.0, 5.0, "Run up... jump..."),
            ("bball/2.mp4", 0.3, 3.4, "DUNK."),
            ("bball/4.mp4", 0.0, 4.6, "The hoop is 3.05 m high, the same since 1891"),
            ("bball/3.mp4", 5.0, 4.0, "Most people can't even touch the rim"),
        ],
        "cta": "Can you dunk?",
        "caption": "Could you do this? 🏀 The hoop is 3.05 m high. Can you dunk? 👇",
        "hashtags": ["#basketball", "#dunk", "#hoops", "#streetball", "#sports", "#shorts"],
        "credits": ["Sabahudin Causevic", "cottonbro studio", "Airam Dato-on", "Gerardo Rendon"],
    },
    "moto": {
        "out": "34-send-it-or-skip-it",
        "hook": "Send it or skip it?",
        "music": "hype",
        "segments": [
            ("moto/1.mp4", 3.0, 5.0, "Full throttle"),
            ("moto/2.mp4", 4.0, 4.0, "Sand, speed, no fear"),
            ("moto/3.mp4", 2.0, 4.0, "Pro riders can fly over 30 m in one jump"),
            ("moto/4.mp4", 0.0, 3.6, "Send it."),
        ],
        "cta": "Would you hit this jump?",
        "caption": "Send it or skip it? 🏍️ Pro riders can fly over 30 m in one jump! Would you? 👇",
        "hashtags": ["#motocross", "#dirtbike", "#sendit", "#mx", "#extremesports", "#shorts"],
        "credits": ["Alfredo Pasta", "Habeeb Sujan", "setengah lima sore"],
    },
    "tennis": {
        "out": "35-could-you-return-this-serve",
        "hook": "Could you return this serve?",
        "music": "epic",
        "segments": [
            ("tennis/1.mp4", 0.5, 4.4, "Toss... and serve"),
            ("tennis/2.mp4", 4.0, 4.0, "Pro serves can top 250 km/h"),
            ("tennis/3.mp4", 2.0, 4.0, "That gives you less than half a second to react"),
            ("tennis/4.mp4", 1.0, 4.2, "Blink and it's gone"),
        ],
        "cta": "Could you return it?",
        "caption": "Could you return a 250 km/h serve? 🎾 Less than half a second to react 👇",
        "hashtags": ["#tennis", "#serve", "#sports", "#reaction", "#athlete", "#shorts"],
        "credits": ["cottonbro studio", "Antoni Shkraba"],
    },
    "box": {
        "out": "36-boxing-is-mental",
        "hook": "Boxing is 90% mental",
        "music": "hype",
        "segments": [
            ("box/2.mp4", 1.0, 4.0, "Every champion starts here"),
            ("box/1.mp4", 2.0, 4.0, "Jab. Cross. Hook."),
            ("box/3.mp4", 3.0, 4.2, "A pro round lasts 3 minutes... and feels like 30"),
            ("box/4.mp4", 1.5, 4.0, "Discipline beats talent"),
        ],
        "cta": "Would you step in the ring?",
        "caption": "Boxing is 90% mental 🥊 Would you step in the ring? 👇",
        "hashtags": ["#boxing", "#training", "#fitness", "#motivation", "#combatsports", "#shorts"],
        "credits": ["Julia Larson", "Annushka Ahuja"],
    },
    "parkour": {
        "out": "37-parkour-is-insane",
        "hook": "Parkour is insane",
        "music": "hype",
        "segments": [
            ("parkour/1.mp4", 0.3, 3.6, "The city is a playground"),
            ("parkour/2.mp4", 0.3, 5.0, "Parkour started in France in the late 1980s"),
            ("parkour/3.mp4", 1.5, 4.4, "Crowds stop to watch"),
            ("parkour/4.mp4", 9.0, 4.0, "Years of practice for one perfect move"),
        ],
        "cta": "Could you do a backflip?",
        "caption": "Parkour is insane 🤸 Could you do a backflip? 👇",
        "hashtags": ["#parkour", "#freerunning", "#backflip", "#flip", "#sports", "#shorts"],
        "credits": ["Manish Jain", "Alejandro De Roa", "Ali Alcantara", "Habeeb Sujan"],
    },
    "kart": {
        "out": "39-pov-go-karting",
        "hook": "POV: go-karting",
        "music": "hype",
        "segments": [
            ("kart/4.mp4", 8.4, 3.0, "Helmet on."),
            ("kart/4.mp4", 1.0, 2.6, "Foot down."),
            ("kart/2.mp4", 12.0, 4.0, "Full send through the corners"),
            ("kart/3.mp4", 5.0, 4.2, "Racing karts can top 100 km/h, centimetres off the ground"),
            ("kart/5.mp4", 4.0, 3.8, "Almost every F1 champion started in karting"),
            ("kart/2.mp4", 30.0, 3.6, "One more lap?"),
        ],
        "cta": "Would you race?",
        "caption": "POV: go-karting 🏎️ Racing karts can top 100 km/h, centimetres off the ground! Would you race? 👇",
        "hashtags": ["#karting", "#gokart", "#racing", "#f1", "#motorsport", "#shorts"],
        "credits": ["Tima Miroshnichenko", "Joan Lahoz"],
    },
    "zip": {
        "out": "41-dont-look-down",
        "hook": "Don't look down",
        "music": "epic",
        "segments": [
            ("zip/2.mp4", 2.0, 4.4, "POV: you look down..."),
            ("zip/2.mp4", 10.0, 4.0, "...and there's nothing below your feet"),
            ("zip/4.mp4", 0.3, 3.8, "The world's longest zipline is about 2.8 km (UAE)"),
            ("bungee/3.mp4", 5.0, 3.6, "Or would you rather hang off a cliff?"),
            ("zip/2.mp4", 18.0, 4.0, "Hold on tight..."),
        ],
        "cta": "Would you ride this?",
        "caption": "Don't look down 😳 The world's longest zipline is about 2.8 km! Would you ride this? 👇",
        "hashtags": ["#zipline", "#heights", "#adrenaline", "#adventure", "#pov", "#shorts"],
        "credits": ["Kaan Bugra Goksin", "Dr Photographer", "Muhamad Arif Ikhwani"],
    },
}


def read_frames(path, start, dur):
    vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}"
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(start), "-t", str(dur), "-i", path,
                          "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    n = len(raw) // (W * H * 3)
    return [raw[k * W * H * 3:(k + 1) * W * H * 3] for k in range(n)]


def soundtrack(path, dur, cuts, style):
    n = int(dur * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(9)
    if style == "hype":
        make_audio(path, dur, cuts, 3)
        return
    mix = np.zeros(n)

    def hz(m):
        return 440 * 2 ** ((m - 69) / 12)

    def put(sig, at, g=1.0):
        s = int(at * SR)
        e = min(n, s + len(sig))
        if 0 <= s < n:
            mix[s:e] += sig[:e - s] * g

    if style == "chill":  # lo-fi: jazzy pad, soft kick/snare, vinyl crackle, campfire pops
        bpm = 78
        beat = 60 / bpm
        prog = [(53, 57, 60, 64), (52, 55, 59, 62), (50, 53, 57, 60), (48, 52, 55, 59)]
        bar = 4 * beat
        for b in range(int(dur / bar) + 1):
            x = np.arange(int(bar * SR)) / SR
            env = np.minimum(1, x / 0.4) * np.minimum(1, (bar - x) / 0.4)
            pad = sum(np.sin(2 * np.pi * hz(m) * x) * (1 + 0.2 * np.sin(2 * np.pi * 0.5 * x)) for m in prog[b % 4])
            put(pad * env, b * bar, 0.05)
            for q in range(4):
                kt = np.arange(int(0.25 * SR)) / SR
                if q in (0, 2):
                    put(np.sin(2 * np.pi * np.cumsum(50 + 80 * np.exp(-kt * 30)) / SR) * np.exp(-kt * 12), b * bar + q * beat, 0.35)
                else:
                    nz = rng.standard_normal(len(kt))
                    put(np.convolve(nz, np.ones(6) / 6, "same") * np.exp(-kt * 18), b * bar + q * beat, 0.25)
        mix += (rng.random(n) > 0.9993) * rng.uniform(-0.3, 0.3, n)               # vinyl crackle
        pops = np.convolve((rng.random(n) > 0.9997) * rng.uniform(-1, 1, n), np.exp(-np.arange(200) / 30), "same")
        mix += pops * 0.25                                                          # fire pops
    else:  # epic: wind, deep drums, rising strings
        nz = rng.standard_normal(n)
        wind = np.convolve(nz, np.ones(40) / 40, "same") * (0.6 + 0.4 * np.sin(t * 0.9))
        mix += wind * 1.5
        for k in range(int(dur / 0.9)):
            at = k * 0.9
            x = np.arange(int(0.6 * SR)) / SR
            g = 0.5 + 0.4 * (k % 2 == 0)
            put(np.sin(2 * np.pi * np.cumsum(45 + 70 * np.exp(-x * 18)) / SR) * np.exp(-x * 6), at, g * 0.6)
        prog = [(45, 52, 57, 64), (41, 48, 57, 60), (48, 55, 60, 64), (43, 50, 55, 62)]
        seg = dur / 4
        for j, ch in enumerate(prog):
            x = np.arange(int((seg + 0.5) * SR)) / SR
            env = np.minimum(1, x / 0.8) * np.minimum(1, (seg + 0.5 - x) / 0.5)
            put(sum(np.sin(2 * np.pi * hz(m) * x) + 0.4 * np.sin(4 * np.pi * hz(m) * x) for m in ch) * env, j * seg, 0.03 + 0.01 * j)
        for c in cuts:
            x = np.arange(int(0.5 * SR)) / SR
            put(np.convolve(rng.standard_normal(len(x)), np.ones(4) / 4, "same") * (x / 0.5) ** 2, c - 0.5, 0.35)  # whoosh
    fade = np.minimum(1, np.minimum(t / 0.4, (dur - t) / 1.2))
    mix = np.tanh(mix * 1.3) * 0.85 * fade
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


def make(key):
    cfg = REELS[key]
    out = os.path.join(HERE, "output", cfg["out"] + ".mp4")
    total = sum(s[2] for s in cfg["segments"])
    cuts, acc = [], 0.0
    for s in cfg["segments"]:
        cuts.append(acc)
        acc += s[2]
    wav = out + ".wav"
    soundtrack(wav, total, cuts, cfg["music"])

    hook = text_block(cfg["hook"].upper(), 92, (255, 255, 255), W - 140, stroke=6)
    caps = [text_block(s[3], 74, (255, 255, 255), W - 140, stroke=6) for s in cfg["segments"]]
    cta = text_block(cfg["cta"], 96, (255, 230, 90), W - 140, stroke=6)
    cta2 = pill("Follow for more", font(FONT_BLACK, 50), (20, 20, 20), (255, 230, 90, 255))
    shade = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(shade)
    for y in range(0, 900):
        sd.line((0, y, W, y), fill=int(150 * (1 - y / 900) ** 1.5))
    top_shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    top_shade.putalpha(shade)

    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out,
    ], stdin=subprocess.PIPE)
    t0 = 0.0
    for si, (path, start, dur, _) in enumerate(cfg["segments"]):
        frames = read_frames(os.path.join(BROLL, path), start, dur)
        nf = int(round(dur * FPS))
        for k in range(nf):
            raw = frames[min(k, len(frames) - 1)]
            img = Image.frombytes("RGB", (W, H), raw)
            lt = k / FPS
            t = t0 + lt
            z = 1.0 + 0.07 * (lt / dur)  # slow push-in
            cw, ch = W / z, H / z
            img = img.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2)).convert("RGBA")
            img.alpha_composite(top_shade)
            if si and lt < 0.12:  # flash cut
                img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - lt / 0.12)))))
            if t < 2.4:
                paste_center(img, hook, W / 2, 330, 0.85 + 0.15 * ease_back(t / 0.4), min(1, t / 0.15))
                if t > 1.0:
                    paste_center(img, caps[si], W / 2, 330 + hook.height / 2 + 30 + caps[si].height / 2, 1, min(1, (t - 1.0) / 0.2))
            elif t > total - 2.2:
                et = t - (total - 2.2)
                paste_center(img, cta, W / 2, 420, 0.8 + 0.2 * ease_back(et / 0.4), min(1, et / 0.2))
                paste_center(img, cta2, W / 2, 420 + cta.height / 2 + 60, ease_back((et - 0.3) / 0.4), 1 if et > 0.3 else 0)
            else:
                pop = ease_back(min(1, lt / 0.3)) if lt < 0.3 else 1
                paste_center(img, caps[si], W / 2, 400, 0.9 + 0.1 * pop, min(1, lt / 0.15) if si else 1)
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((60, 120, W - 60, 132), radius=6, fill=(255, 255, 255, 90))
            d.rounded_rectangle((60, 120, 60 + (W - 120) * t / total, 132), radius=6, fill=(255, 230, 90, 255))
            ff.stdin.write(img.convert("RGB").tobytes())
        t0 += dur
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    with open(os.path.join(HERE, "output", cfg["out"] + ".txt"), "w") as f:
        f.write(cfg["caption"] + "\n\n" + " ".join(cfg["hashtags"]) + "\n\n"
                "Footage: " + ", ".join(cfg["credits"]) + " via Pexels (pexels.com)\n")
    print(f"✓ {out} ({total:.1f}s)")


if __name__ == "__main__":
    for key in (sys.argv[1:] or list(REELS)):
        make(key)
