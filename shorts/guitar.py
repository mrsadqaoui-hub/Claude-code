#!/usr/bin/env python3
"""Faceless silhouette guitarist short: synthwave sunset + an original track that
goes from an 80s rock-ballad solo into a heavy riff and shred section. The
animation (picking, fretting, headbang, lightning) is driven by the same note
data as the audio, so the hands play in time.

Usage: python3 guitar.py [output.mp4]
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate import (FONT_BLACK, FONT_BOLD, emoji_img, ease_back, ease_out,  # noqa: E402
                      font, paste_center, pill, text_block)

W, H, FPS, SR = 1080, 1920, 30, 44100
BPM = 84
BEAT = 60 / BPM
BAR = 4 * BEAT
S16 = BEAT / 4
HORIZON = 1350

# ---------------------------------------------------------------- song -----
# bar 0 intro | 1-7 ballad solo (7 = build) | 8-13 heavy | 14 final chord
CHORDS = [45, 45, 41, 48, 43, 41, 43, 45, 40, 40, 40, 40, 40, 40, 45]
INTRO, BALLAD, BUILD, HEAVY, END = range(5)
SECTION = [INTRO] + [BALLAD] * 6 + [BUILD] + [HEAVY] * 6 + [END]
HEAVY_START = 8 * BAR
HEAVY_END = 14 * BAR
TOTAL = len(CHORDS) * BAR + 1.8

# heavy riff, 16 sixteenths per bar: semitones above low E (E2=40); 0 = palm-muted chug,
# >0 = ringing power-chord accent, None = rest
RIFF_A = [0, 0, 0, 0, 0, 0, 3, None, 0, 0, 0, 0, 5, None, 6, 5]
RIFF_B = [0, 0, 0, 0, 0, 0, 3, None, 0, 0, 8, None, 7, None, 5, 3]
RIFF_FILL = [0, 0, 0, 0, 3, 3, 5, 5, 6, 6, 7, 7, 8, 8, 10, 10]
RIFFS = [RIFF_A, RIFF_B, RIFF_A, RIFF_B, RIFF_A, RIFF_FILL]

# lead: (bar, beat in bar, length in beats, midi, bend-from or None)
LEAD = [
    (1, 0, 1.5, 76, 74), (1, 1.5, .5, 74, None), (1, 2, .5, 72, None), (1, 2.5, .5, 69, None), (1, 3, 1, 72, None),
    (2, 0, 2, 77, 76), (2, 2, .5, 76, None), (2, 2.5, .5, 74, None), (2, 3, 1, 72, None),
    (3, 0, 1, 79, None), (3, 1, .5, 76, None), (3, 1.5, .5, 79, None), (3, 2, 2, 84, 81),
    (4, 0, .5, 83, None), (4, .5, .5, 81, None), (4, 1, .5, 79, None), (4, 1.5, .5, 76, None), (4, 2, 2, 79, None),
    (5, 0, .25, 77, None), (5, .25, .25, 79, None), (5, .5, .25, 81, None), (5, .75, .25, 84, None),
    (5, 1, 1.5, 86, 84), (5, 2.5, .5, 84, None), (5, 3, 1, 81, None),
    (6, 0, .5, 79, None), (6, .5, .5, 81, None), (6, 1, .5, 83, None), (6, 1.5, .5, 86, None), (6, 2, 2, 83, None),
    (7, 0, 4, 81, 79),
]
SHRED_DOWN = [88, 86, 83, 86, 83, 81, 83, 81, 79, 81, 79, 76, 79, 76, 74, 76]
SHRED_UP = [76, 79, 81, 83, 81, 83, 86, 88, 86, 88, 91, 88, 86, 83, 86, 88]
for i, m in enumerate(SHRED_DOWN):
    LEAD.append((11, i / 4, .25, m, None))
for i, m in enumerate(SHRED_UP):
    LEAD.append((12, i / 4, .25, m, None))
LEAD += [(13, 0, 2, 91, 89), (13, 2, .5, 88, None), (13, 2.5, .5, 86, None), (13, 3, 1, 88, 86),
         (14, 0, 4.5, 93, 91)]
INTRO_ARP = [57, 60, 64, 69, 64, 60, 64, 69]


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def lead_notes():
    return sorted((b * BAR + bt * BEAT, ln * BEAT, m, bend) for b, bt, ln, m, bend in LEAD)


def riff_hits():
    """(time, semitone offset, length) for every riff hit in the heavy section."""
    hits = []
    for k, riff in enumerate(RIFFS):
        base = HEAVY_START + k * BAR
        for q, off in enumerate(riff):
            if off is None:
                continue
            ring = 2 if (q + 1 < 16 and riff[q + 1] is None) else 1
            hits.append((base + q * S16, off, (0.085 if off == 0 else 0.16) * ring))
    return hits


def ks_pluck(freq, dur, decay=0.996, bright=0.5, seed=0):
    """Karplus-Strong string, computed one period at a time with numpy."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    p = max(2, int(SR / freq))
    buf = rng.uniform(-1, 1, p)
    buf = bright * buf + (1 - bright) * np.convolve(buf, [0.5, 0.5], mode="same")
    out = np.empty(n + p)
    out[:p] = buf
    i = p
    while i < n + p:
        j = min(i + p, n + p)
        prev = out[i - p:j - p]
        prev2 = out[i - p - 1:j - p - 1] if i - p - 1 >= 0 else np.concatenate([[0], out[i - p:j - p - 1]])
        out[i:j] = decay * 0.5 * (prev + prev2[:len(prev)])
        i = j
    return out[p:]


def lowpass(x, cutoff):
    a = math.exp(-2 * math.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def fft_convolve(x, ir):
    n = len(x) + len(ir) - 1
    nfft = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[:len(x)]


def place(buf, sig, at):
    s = int(at * SR)
    if 0 <= s < len(buf):
        e = min(len(buf), s + len(sig))
        buf[s:e] += sig[:e - s]


def render_audio(path):
    rng = np.random.default_rng(7)
    n = int(TOTAL * SR)
    t = np.arange(n) / SR

    # --- lead: band-limited saw with slides, bends and vibrato -> overdrive
    notes = lead_notes()
    f = np.zeros(n)
    amp = np.zeros(n)
    for k, (st, ln, m, bend) in enumerate(notes):
        s, e = int(st * SR), min(n, int((st + ln) * SR))
        tt = np.arange(e - s) / SR
        target = hz(m)
        if bend is not None:
            g = np.clip(tt / 0.16, 0, 1)
            seg = hz(bend) * (target / hz(bend)) ** (g * g * (3 - 2 * g))
        elif k and notes[k - 1][0] + notes[k - 1][1] >= st - 1e-6:
            prev = hz(notes[k - 1][2])
            g = np.clip(tt / 0.025, 0, 1)
            seg = prev * (target / prev) ** g
        else:
            seg = np.full(e - s, target)
        depth = np.clip((tt - 0.28) / 0.4, 0, 1) * (0.016 if st >= HEAVY_START else 0.012) * (ln > 0.6)
        seg = seg * (1 + depth * np.sin(2 * np.pi * 5.8 * tt))
        f[s:e] = seg
        env = np.minimum(1, tt / 0.005) * np.clip((ln - tt) / 0.05 + 0.15, 0, 1)
        amp[s:e] = env * (0.85 + 0.15 * np.exp(-tt * 6))
    zero = f == 0
    idx = np.where(~zero, np.arange(n), 0)
    np.maximum.accumulate(idx, out=idx)
    f = np.where(zero, f[idx], f)
    f[f == 0] = hz(69)
    phase = np.cumsum(2 * np.pi * f / SR)
    saw = sum(np.sin(k * phase) / k for k in range(1, 11))
    drive = np.where(t >= HEAVY_START - 0.05, 5.5, 3.2)
    lead = lowpass(np.tanh(saw * drive) * amp, 3900) * 0.30

    # --- rhythm guitar
    rhythm = np.zeros(n)
    for b, root in enumerate(CHORDS):
        sec = SECTION[b]
        if sec in (BALLAD, BUILD):
            for q in range(8):
                for k, iv in enumerate((0, 7, 12)):
                    sig = ks_pluck(hz(root + iv), 0.22, decay=0.985, seed=b * 50 + q * 3 + k)
                    place(rhythm, sig * (1.0 if q % 2 == 0 else 0.8) * 0.7, b * BAR + q * BEAT / 2 + k * 0.004)
        elif sec == END:
            for k, iv in enumerate((0, 7, 12, 19)):
                place(rhythm, ks_pluck(hz(root - 12 + iv), 3.0, decay=0.9993, seed=777 + k) * 1.3, b * BAR + k * 0.012)
    heavy = np.zeros(n)
    for i, (at, off, ln) in enumerate(riff_hits()):
        root = 40 + off
        chord = (0, 7, 12) if off else (0, 7)
        for k, iv in enumerate(chord):
            sig = ks_pluck(hz(root + iv), ln + 0.03, decay=0.99 if off else 0.97, bright=0.7, seed=3000 + i * 4 + k)
            env = np.minimum(1, (ln + 0.03 - np.arange(len(sig)) / SR) / 0.02)
            place(heavy, sig * np.clip(env, 0, 1) * (0.9 if off == 0 else 1.15), at + k * 0.003)
    rhythm = lowpass(np.tanh(rhythm * 2.5), 2600) * 0.16
    heavy = lowpass(np.tanh(heavy * 7.0), 3000) * 0.22

    # --- intro arpeggio
    arp = np.zeros(n)
    for q, m in enumerate(INTRO_ARP):
        place(arp, ks_pluck(hz(m), 1.6, decay=0.998, bright=0.3, seed=900 + q) * 0.22, q * BEAT / 2)

    # --- bass + pad
    bass = np.zeros(n)
    pad = np.zeros(n)
    for b, root in enumerate(CHORDS):
        sec = SECTION[b]
        if sec in (INTRO, BALLAD, BUILD):
            s, e = int(b * BAR * SR), min(n, int((b + 1) * BAR * SR))
            tt = np.arange(e - s) / SR
            env = np.minimum(1, tt / 0.4) * np.minimum(1, (e - s) / SR - tt + 0.05)
            third = 3 if root == 45 else 4
            for m in (root + 12, root + 12 + third, root + 19):
                pad[s:e] += (np.sin(2 * np.pi * hz(m) * tt) * 0.5 + 0.2 * np.sin(4 * np.pi * hz(m) * tt * 1.004)) * env
        if sec in (BALLAD, BUILD):
            for q in range(8):
                bt = np.arange(int(BEAT / 2 * SR)) / SR
                fr = hz(root - 12)
                place(bass, (np.sin(2 * np.pi * fr * bt) + 0.3 * np.sin(4 * np.pi * fr * bt)) * np.exp(-bt * 3),
                      b * BAR + q * BEAT / 2)
        if sec == END:
            bt = np.arange(int(3 * SR)) / SR
            place(bass, np.sin(2 * np.pi * hz(root - 24) * bt) * np.exp(-bt * 1.2) * 1.3, b * BAR)
    for at, off, ln in riff_hits():
        bt = np.arange(int((ln + 0.02) * SR)) / SR
        fr = hz(28 + off)
        place(bass, (np.sin(2 * np.pi * fr * bt) + 0.5 * np.sin(4 * np.pi * fr * bt)) * np.exp(-bt * 8) * 1.1, at)
    pad *= 0.05
    bass = np.tanh(bass * 1.4) * 0.28

    # --- drums
    drums = np.zeros(n)
    snare_bus = np.zeros(n)

    def kick(at, g=1.0):
        kt = np.arange(int(0.3 * SR)) / SR
        fr = 48 + 110 * np.exp(-kt * 30)
        place(drums, np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-kt * 10) * g, at)

    def snare(at, g=1.0):
        st = np.arange(int(0.3 * SR)) / SR
        sig = rng.standard_normal(len(st)) * np.exp(-st * 16) * 0.8 + np.sin(2 * np.pi * 190 * st) * np.exp(-st * 22)
        place(snare_bus, sig * g, at)

    def cymbal(at, g=1.0, dur=1.4, k=3.0):
        ct = np.arange(int(dur * SR)) / SR
        c = rng.standard_normal(len(ct))
        c = c - np.convolve(c, np.ones(6) / 6, mode="same")
        place(drums, c * np.exp(-ct * k) * g, at)

    for q in range(4):  # fill into the ballad
        snare(BAR - BEAT + q * BEAT / 4, 0.4 + 0.15 * q)
    for b in range(len(CHORDS)):
        base = b * BAR
        sec = SECTION[b]
        if sec == BALLAD:
            for at in (0, 2 * BEAT, 2.5 * BEAT):
                kick(base + at)
            for at in (BEAT, 3 * BEAT):
                snare(base + at)
            for q in range(8):
                cymbal(base + q * BEAT / 2, 0.12 if q % 2 else 0.07, 0.05, 80)
        elif sec == BUILD:
            kick(base)
            snare(base + BEAT)
            cymbal(base, 0.25)
            for q in range(4):  # 16ths then 32nds, swelling
                snare(base + 2 * BEAT + q * S16, 0.35 + 0.07 * q)
            for q in range(8):
                snare(base + 3 * BEAT + q * S16 / 2, 0.6 + 0.05 * q)
        elif sec == HEAVY:
            cymbal(base, 0.55 if b == 8 else 0.4)
            for q in range(16):
                kick(base + q * S16, 0.85 if q % 4 == 0 else 0.6)
            for at in (BEAT, 3 * BEAT):
                snare(base + at, 1.15)
            for q in range(8):
                cymbal(base + q * BEAT / 2, 0.16, 0.25, 14)
        elif sec == END:
            kick(base, 1.2)
            snare(base, 1.1)
            cymbal(base, 0.6, 3.0, 1.4)
    # riser into the heavy part
    rs, re_ = int((HEAVY_START - BAR) * SR), int(HEAVY_START * SR)
    rt = np.arange(re_ - rs) / SR
    ramp = (rt / rt[-1]) ** 2
    noise = rng.standard_normal(len(rt))
    riser = (noise - np.convolve(noise, np.ones(12) / 12, mode="same")) * ramp * 0.25
    riser += np.sin(2 * np.pi * np.cumsum(180 + 1400 * ramp) / SR) * ramp * 0.08
    drums[rs:re_] += riser

    # --- space: delay on lead, synthetic stereo reverb
    ir_t = np.arange(int(2.2 * SR)) / SR
    irs = []
    for pre in (200, 260):
        ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t * 2.6)
        ir[:pre] = 0
        irs.append(ir / np.sqrt((ir ** 2).sum()))
    d = int(BEAT * 0.75 * SR)
    delayed = np.zeros(n)
    for k in range(1, 5):
        delayed[d * k:] += lead[:n - d * k] * (0.38 ** k)
    in_heavy = (t >= HEAVY_START) & (t < HEAVY_END)
    delayed *= np.where(in_heavy, 0.45, 1.0)
    wet_src = lead * 0.9 + delayed + snare_bus * 0.7 + rhythm * 0.3 + pad + arp * 0.8 + heavy * 0.12
    wet = [fft_convolve(wet_src, ir) * 0.5 for ir in irs]
    common = lead + rhythm + bass + drums + snare_bus * 0.55 + pad
    Lch = common + delayed * 0.6 + heavy * 1.05 + arp * 1.15 + wet[0]
    Rch = common + np.roll(delayed, int(0.012 * SR)) * 0.6 + heavy * 0.95 + arp * 0.85 + wet[1]
    fade = np.clip((TOTAL - t) / 1.4, 0, 1)
    mix = np.stack([Lch, Rch], axis=1) * fade[:, None]
    mix /= np.abs(mix).max() / 0.95
    mix = np.tanh(mix * 1.25) / np.tanh(1.25)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32000).astype(np.int16).tobytes())


# --------------------------------------------------------------- visuals ---
INK = (14, 6, 26)
NEON, NEON_RED = np.array([255, 60, 190.0]), np.array([255, 70, 30.0])
CYAN = (70, 230, 255)


def mixc(a, b, h):
    return tuple(int(v) for v in np.array(a, float) * (1 - h) + np.array(b, float) * h)


def build_sky(top, mid, low, sun_top, sun_bot, glow):
    ys = np.linspace(0, 1, HORIZON)[:, None]
    top, mid, low = (np.array(c, float) for c in (top, mid, low))
    col = np.where(ys < 0.6, top + (mid - top) * (ys / 0.6), mid + (low - mid) * ((ys - 0.6) / 0.4))
    img = Image.new("RGBA", (W, H), (8, 2, 18, 255))
    img.paste(Image.fromarray(np.clip(np.repeat(col[:, None, :], W, axis=1), 0, 255).astype(np.uint8)), (0, 0))
    cx, cy, r = W // 2, 1150, 330
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse((cx - r - 90, cy - r - 90, cx + r + 90, cy + r + 90), fill=glow + (120,))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(80)))
    yy, xx = np.mgrid[0:2 * r, 0:2 * r]
    k = (yy / (2 * r))[..., None]
    sun = np.zeros((2 * r, 2 * r, 4), dtype=np.uint8)
    sun[..., :3] = (np.array(sun_top) * (1 - k) + np.array(sun_bot) * k).astype(np.uint8)
    sun[..., 3] = ((xx - r) ** 2 + (yy - r) ** 2 <= r * r) * 255
    for i in range(7):
        y0 = int(r + 40 + i * 42)
        sun[y0:y0 + 4 + i * 3, :, 3] = 0
    img.alpha_composite(Image.fromarray(sun, "RGBA"), (cx - r, cy - r))
    return img


def floor_layer(phase, h):
    hgt = H - HORIZON
    a = np.linspace(0, 1, hgt)[:, None]
    base = np.array(mixc((40, 8, 60), (45, 6, 10), h), float) * (1 - a) + np.array([8, 2, 18.0]) * a
    img = Image.fromarray(np.repeat(base[:, None, :], W, axis=1).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    line = mixc(NEON, NEON_RED, h)
    for i in range(14):
        z = ((i + phase) % 14) / 14
        d.line((0, hgt * z ** 2.3, W, hgt * z ** 2.3), fill=line + (int(60 + 180 * z),), width=max(2, int(1 + 5 * z)))
    for k in range(-10, 11):
        d.line((W / 2 + k * 18, 0, W / 2 + k * 230, hgt), fill=line + (150,), width=3)
    d.line((0, 1, W, 1), fill=mixc((255, 150, 220), (255, 170, 90), h) + (255,), width=4)
    return img


def rot(B, u, v, ang):
    du = (math.cos(ang), math.sin(ang))
    return (B[0] + u * du[0] - v * du[1], B[1] + u * du[1] + v * du[0])


def ellipse_pts(B, cu, rx, ry, ang, n=40):
    return [rot(B, cu + rx * math.cos(a), ry * math.sin(a), ang) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]


def limb(d, pts, w, fill):
    for a, b in zip(pts, pts[1:]):
        d.line((*a, *b), fill=fill, width=w)
    for p in pts:
        d.ellipse((p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2), fill=fill)


def draw_guitarist(t, st):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    h = st["h"]
    ph = (t / BEAT) % 1
    groove = (1 - math.cos(2 * math.pi * ph)) / 2
    oy = (10 + 8 * h) * groove if t > BAR else 3 * math.sin(t * 2)
    ink = INK + (255,)
    neon = mixc(NEON, NEON_RED, h)

    d.polygon([(455, 1250 + oy), (545, 1250 + oy), (452, 1790), (372, 1790)], fill=ink)
    d.polygon([(535, 1250 + oy), (625, 1250 + oy), (708, 1790), (628, 1790)], fill=ink)
    d.ellipse((340, 1765, 470, 1815), fill=ink)
    d.ellipse((615, 1765, 745, 1815), fill=ink)
    d.polygon([(400, 885 + oy), (680, 885 + oy), (668, 980 + oy), (648, 1100 + oy), (640, 1275 + oy),
               (440, 1275 + oy), (432, 1100 + oy), (412, 980 + oy)], fill=ink)
    for x in (430, 650):
        d.ellipse((x - 55, 860 + oy, x + 55, 970 + oy), fill=ink)
    d.rectangle((508, 820 + oy, 572, 900 + oy), fill=ink)
    # head: gentle nod in the ballad, full headbang in the heavy part
    if t > BAR:
        nod = (6 + 34 * h) * (math.sin(2 * math.pi * ph) if h < 0.5 else (1 - abs(math.cos(math.pi * ph))))
    else:
        nod = 0
    hx, hy = 540 + nod * 0.15, 752 + oy + abs(nod) * 0.9
    d.polygon([(540 - 72, 752 + oy - 10), (540 + 72, 752 + oy - 10), (540 + 95, 752 + oy + 135), (540 - 95, 752 + oy + 135)],
              fill=ink)
    d.ellipse((hx - 74, hy - 98, hx + 74, hy + 70), fill=ink)
    d.ellipse((hx - 22, hy - 118, hx + 22, hy - 80), fill=ink)

    ang = math.radians(207) + (0.03 + 0.04 * h) * math.sin(t * (1.3 + 4 * h))
    B = (585, 1160 + oy)
    body = (32, 12, 48, 255)
    d.polygon(ellipse_pts(B, -40, 150, 125, ang), fill=body, outline=neon + (255,), width=5)
    d.polygon(ellipse_pts(B, 70, 105, 95, ang), fill=body)
    d.polygon([rot(B, 120, -17, ang), rot(B, 470, -13, ang), rot(B, 470, 13, ang), rot(B, 120, 17, ang)],
              fill=body, outline=neon + (200,), width=3)
    d.polygon([rot(B, 470, -22, ang), rot(B, 560, -28, ang), rot(B, 565, 20, ang), rot(B, 470, 22, ang)],
              fill=body, outline=neon + (220,), width=3)
    vib = st["vib"]
    for s in range(4):
        v0 = -9 + s * 6
        a, b = rot(B, -70, v0 + vib * 3 * math.sin(t * 90 + s), ang), rot(B, 470, v0 * 0.7, ang)
        d.line((*a, *b), fill=CYAN + (int(110 + 120 * vib),), width=2)
    for u in (-10, 40):
        d.polygon([rot(B, u - 8, -40, ang), rot(B, u + 8, -40, ang), rot(B, u + 8, 40, ang), rot(B, u - 8, 40, ang)],
                  fill=(60, 20, 80, 255))

    H1 = rot(B, 440 - st["fret"] * 280, 26, ang)
    S1 = (420, 905 + oy)
    limb(d, [S1, ((S1[0] + H1[0]) / 2 - 60, (S1[1] + H1[1]) / 2 + 95), H1], 52, ink)
    d.ellipse((H1[0] - 32, H1[1] - 32, H1[0] + 32, H1[1] + 32), fill=ink)
    pk = st["pick"]
    H2 = rot(B, 10, -60 + pk * 70, ang)
    S2 = (662, 905 + oy)
    limb(d, [S2, (775 + pk * 8, 1095 + oy - pk * 15), H2], 56, ink)
    d.ellipse((H2[0] - 34, H2[1] - 34, H2[0] + 34, H2[1] + 34), fill=ink)
    return lay, H2


def bolt(seed):
    rng = np.random.default_rng(seed)
    x, y = rng.uniform(120, W - 120), 0
    pts = [(x, y)]
    while y < rng.uniform(700, 1050):
        x += rng.uniform(-70, 70)
        y += rng.uniform(50, 110)
        pts.append((x, y))
    return pts


def heavy_level(t):
    if t < HEAVY_START:
        return 0.0
    if t < HEAVY_END:
        return min(1.0, (t - HEAVY_START) / 0.25)
    return max(0.35, 1 - (t - HEAVY_END) / 1.5 * 0.65)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "output", "08-silhouette-guitar.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    wav = out + ".wav"
    render_audio(wav)

    sky_cool = build_sky((12, 4, 40), (90, 20, 120), (255, 90, 120), (255, 225, 90), (255, 50, 150), (255, 80, 160))
    sky_hot = build_sky((20, 0, 6), (110, 8, 18), (255, 80, 30), (255, 210, 60), (230, 20, 20), (255, 60, 20))
    rng = np.random.default_rng(3)
    stars = [(rng.uniform(0, W), rng.uniform(0, HORIZON * 0.55), rng.uniform(1, 3.2), rng.uniform(0, 6.28))
             for _ in range(90)]
    notes = lead_notes()
    riff = riff_hits()
    lead_on = [n[0] for n in notes]
    pick_onsets = sorted([q * BEAT / 2 for q in range(len(INTRO_ARP))] + [o for o in lead_on if o < HEAVY_START]
                         + [r[0] for r in riff] + [HEAVY_END])
    flashes = [HEAVY_START + k * BAR for k in range(6)] + [HEAVY_START + k * BAR + 2.5 * BEAT for k in (1, 3, 5)] + [HEAVY_END]
    flashes.sort()

    title = text_block("LATE NIGHT SOLO", 104, (255, 255, 255), 960)
    sub = pill("original track", font(FONT_BOLD, 48), (30, 10, 40), (255, 210, 120, 255))
    brand = text_block("WONDERING THE HORIZON", 40, (255, 220, 240), 900, path=FONT_BOLD)
    heavy_txt = text_block("LET'S GET HEAVY", 120, (255, 230, 120), 980, stroke=4)
    cta = text_block("Follow for more", 96, (255, 255, 255), 880)
    guitar_emoji = emoji_img("🎸", 130)

    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out,
    ], stdin=subprocess.PIPE)

    fret, grid = 0.4, 0.0
    sparks = []
    prng = np.random.default_rng(11)
    for fi in range(int(TOTAL * FPS)):
        t = fi / FPS
        h = heavy_level(t)
        grid += (0.6 + 1.8 * h) / FPS
        cur = [nt for nt in notes if nt[0] <= t < nt[0] + nt[1]]
        rcur = [r for r in riff if r[0] <= t < r[0] + max(r[2], S16)]
        if cur:
            target = (cur[0][2] - 66) / 28
        elif rcur:
            target = 0.03 + rcur[0][1] * 0.035
        else:
            target = 0.15 if t < BAR else fret
        fret += (min(1, max(0, target)) - fret) * (0.5 if h > 0.5 else 0.35)
        past = [o for o in pick_onsets if o <= t]
        since = t - past[-1] if past else 9
        pick = (1 if len(past) % 2 else -1) * math.exp(-since * (10 + 14 * h)) * (0.9 - 0.3 * h) + 0.1 * math.sin(t * 3)
        vib = math.exp(-since * 3)
        kick_pulse = math.exp(-((t - BAR) % (BEAT if h > 0.5 else 2 * BEAT)) * 6) if t > BAR else 0
        fpast = [x for x in flashes if x <= t]
        flash = math.exp(-(t - fpast[-1]) * 7) if fpast else 0

        frame = Image.blend(sky_cool, sky_hot, h) if 0 < h < 1 else (sky_hot if h >= 1 else sky_cool.copy())
        if frame is sky_hot:
            frame = sky_hot.copy()
        dd = ImageDraw.Draw(frame)
        for sx, sy, sr, ph in stars:
            dd.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(255, 240, 255, int(120 + 120 * math.sin(t * 2 + ph))))
        if flash > 0.25 and fpast:
            pts = bolt(int(fpast[-1] * 100))
            glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(glow).line(pts, fill=(255, 200, 255, int(255 * flash)), width=18)
            frame.alpha_composite(glow.filter(ImageFilter.GaussianBlur(10)))
            ImageDraw.Draw(frame).line(pts, fill=(255, 255, 255, int(255 * flash)), width=5)
        frame.alpha_composite(floor_layer(grid, h), (0, HORIZON))

        fig, pick_hand = draw_guitarist(t, {"fret": fret, "pick": pick, "vib": vib, "h": h})
        mask = fig.getchannel("A").resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(9)).resize((W, H))
        halo = Image.new("RGBA", (W, H), mixc((255, 120, 210), (255, 110, 40), h) + (0,))
        halo.putalpha(mask.point(lambda v, g=1.1 + 0.5 * kick_pulse + 0.4 * h: int(min(255, v * g))))
        frame.alpha_composite(halo)
        frame.alpha_composite(fig)

        # sparks off the strings in the heavy section
        if h > 0.5 and since < 1 / FPS + 1e-6:
            for _ in range(9):
                sparks.append([pick_hand[0], pick_hand[1], prng.uniform(-22, 22), prng.uniform(-30, -8), 1.0])
        sd = ImageDraw.Draw(frame)
        for sp in sparks:
            sp[0] += sp[2]
            sp[1] += sp[3]
            sp[3] += 1.2
            sp[4] -= 0.045
            if sp[4] > 0:
                sd.line((sp[0], sp[1], sp[0] - sp[2] * 0.8, sp[1] - sp[3] * 0.8),
                        fill=(255, int(190 + 65 * sp[4]), 90, int(255 * sp[4])), width=7)
        sparks = [sp for sp in sparks if sp[4] > 0]

        if flash > 0.02:
            frame.alpha_composite(Image.new("RGBA", (W, H), (255, 235, 255, int(120 * flash))))

        d = ImageDraw.Draw(frame)
        d.rounded_rectangle((60, 120, W - 60, 132), radius=6, fill=(255, 255, 255, 70))
        d.rounded_rectangle((60, 120, 60 + (W - 120) * (t / TOTAL), 132), radius=6,
                            fill=mixc((255, 210, 120), (255, 90, 40), h) + (255,))
        paste_center(frame, brand, W / 2, 200, 1, 0.85)
        if t < 3.4:
            a = min(1, t / 0.4) * (1 - ease_out((t - 3.0) / 0.4))
            paste_center(frame, title, W / 2, 420, 0.8 + 0.2 * ease_back(t / 0.6), a)
            paste_center(frame, sub, W / 2, 420 + title.height / 2 + 40, ease_back((t - 0.4) / 0.4), a)
        lt = t - HEAVY_START
        if 0 <= lt < 2.2:
            jx, jy = prng.normal(0, 6), prng.normal(0, 6)
            a = 1 - ease_out((lt - 1.8) / 0.4)
            paste_center(frame, heavy_txt, W / 2 + jx, 430 + jy, 1.3 - 0.3 * ease_out(lt / 0.25), a)
        if t > TOTAL - 3.4:
            lt = t - (TOTAL - 3.4)
            paste_center(frame, cta, W / 2, 360, 0.8 + 0.2 * ease_back(lt / 0.5), min(1, lt / 0.3))
            paste_center(frame, guitar_emoji, W / 2, 500 + 8 * math.sin(lt * 5), ease_back((lt - 0.3) / 0.4), 1)

        arr = np.asarray(frame.convert("RGB"))
        if h > 0.3 and kick_pulse > 0.2:  # camera shake on the heavy hits
            arr = np.roll(arr, (int(prng.normal(0, 7 * h * kick_pulse)), int(prng.normal(0, 7 * h * kick_pulse))),
                          axis=(0, 1))
        assert arr.shape == (H, W, 3)
        ff.stdin.write(np.ascontiguousarray(arr).tobytes())
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    print(f"✓ {out} ({TOTAL:.1f}s)")


if __name__ == "__main__":
    main()
