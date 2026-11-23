#!/usr/bin/env python3
"""Faceless silhouette guitarist short: synthwave sunset + an original 80s-style
rock-ballad solo, with the animation driven by the same note list as the audio.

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
HORIZON = 1350

# ---------------------------------------------------------------- music ----
CHORDS = [45, 45, 41, 48, 43, 41, 43, 45]          # bar roots: Am Am F C G F G Am
LEAD_START = 1                                     # lead enters on bar 2
# (beat offset from lead start, length in beats, midi note, bend-from or None)
LEAD = [
    (0, 1.5, 76, 74), (1.5, .5, 74, None), (2, .5, 72, None), (2.5, .5, 69, None), (3, 1, 72, None),
    (4, 2, 77, 76), (6, .5, 76, None), (6.5, .5, 74, None), (7, 1, 72, None),
    (8, 1, 79, None), (9, .5, 76, None), (9.5, .5, 79, None), (10, 2, 84, 81),
    (12, .5, 83, None), (12.5, .5, 81, None), (13, .5, 79, None), (13.5, .5, 76, None), (14, 2, 79, None),
    (16, .25, 77, None), (16.25, .25, 79, None), (16.5, .25, 81, None), (16.75, .25, 84, None),
    (17, 1.5, 86, 84), (18.5, .5, 84, None), (19, 1, 81, None),
    (20, .5, 79, None), (20.5, .5, 81, None), (21, .5, 83, None), (21.5, .5, 86, None), (22, 2, 83, None),
    (24, 4, 81, 79),
]
INTRO_ARP = [57, 60, 64, 69, 64, 60, 64, 69]       # clean Am arpeggio, eighths
TOTAL = len(CHORDS) * BAR + 1.6


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def lead_notes():
    out = []
    for b, ln, m, bend in LEAD:
        out.append((LEAD_START * BAR + b * BEAT, ln * BEAT, m, bend))
    return out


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
    for k in range(0, len(x), 4096):
        seg = x[k:k + 4096]
        out = np.empty_like(seg)
        for i, v in enumerate(seg):
            acc = (1 - a) * v + a * acc
            out[i] = acc
        y[k:k + 4096] = out
    return y


def fft_convolve(x, ir):
    n = len(x) + len(ir) - 1
    nfft = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[:len(x)]


def render_audio(path):
    rng = np.random.default_rng(7)
    n = int(TOTAL * SR)
    t = np.arange(n) / SR
    L = np.zeros(n)
    R = np.zeros(n)

    def add(sig, start, gain=1.0, pan=0.0):
        s = int(start * SR)
        if s >= n:
            return
        sig = sig[:n - s] * gain
        L[s:s + len(sig)] += sig * (1 - pan)
        R[s:s + len(sig)] += sig * (1 + pan)

    # --- lead: band-limited saw with slides, bends and vibrato, then overdrive
    notes = lead_notes()
    f = np.zeros(n)
    amp = np.zeros(n)
    for k, (st, ln, m, bend) in enumerate(notes):
        s, e = int(st * SR), min(n, int((st + ln) * SR))
        tt = (np.arange(e - s)) / SR
        target = hz(m)
        if bend is not None:
            start_f = hz(bend)
            g = np.clip(tt / 0.16, 0, 1)
            seg = start_f * (target / start_f) ** (g * g * (3 - 2 * g))
        elif k and notes[k - 1][0] + notes[k - 1][1] >= st - 1e-6:
            prev = hz(notes[k - 1][2])
            g = np.clip(tt / 0.03, 0, 1)
            seg = prev * (target / prev) ** g
        else:
            seg = np.full(e - s, target)
        vib_depth = np.clip((tt - 0.28) / 0.4, 0, 1) * 0.012 * (ln > 0.6)
        seg = seg * (1 + vib_depth * np.sin(2 * np.pi * 5.6 * tt))
        f[s:e] = seg
        env = np.minimum(1, tt / 0.006) * np.minimum(1, (ln - tt) / 0.06 + 0.15)
        env *= 0.85 + 0.15 * np.exp(-tt * 6)
        amp[s:e] = np.clip(env, 0, 1)
    # fill gaps with last pitch so phase stays continuous
    last = hz(69)
    zero = f == 0
    if zero.any():
        idx = np.where(~zero, np.arange(n), 0)
        np.maximum.accumulate(idx, out=idx)
        f = np.where(zero, f[idx], f)
        f[f == 0] = last
    phase = np.cumsum(2 * np.pi * f / SR)
    saw = sum(np.sin(k * phase) / k for k in range(1, 11))
    lead = np.tanh(saw * 3.2) * amp
    lead = lowpass(lead, 3800) * 0.32

    # --- rhythm guitar: palm-muted power chords on eighths (bars 2+), ring-out at the end
    rhythm = np.zeros(n)
    for b, root in enumerate(CHORDS):
        if b == 0:
            continue
        last_bar = b == len(CHORDS) - 1
        hits = [0] if last_bar else range(8)
        for q in hits:
            st = b * BAR + q * BEAT / 2
            dur = 2.6 if last_bar else 0.22
            for k, iv in enumerate((0, 7, 12)):
                sig = ks_pluck(hz(root + iv), dur, decay=0.999 if last_bar else 0.985, seed=b * 50 + q * 3 + k)
                s = int((st + k * 0.004) * SR)
                rhythm[s:s + len(sig)] += sig[:max(0, n - s)] * (1.0 if q % 2 == 0 else 0.8)
    rhythm = lowpass(np.tanh(rhythm * 2.5), 2600) * 0.16

    # --- intro: clean arpeggio
    for q, m in enumerate(INTRO_ARP):
        sig = ks_pluck(hz(m), 1.6, decay=0.998, bright=0.3, seed=900 + q)
        add(sig * 0.22, q * BEAT / 2, pan=(-0.3 if q % 2 else 0.3))

    # --- bass + pad
    bass = np.zeros(n)
    pad = np.zeros(n)
    for b, root in enumerate(CHORDS):
        s, e = int(b * BAR * SR), min(n, int((b + 1) * BAR * SR + (1.5 * SR if b == len(CHORDS) - 1 else 0)))
        tt = np.arange(e - s) / SR
        env = np.minimum(1, tt / 0.4) * np.minimum(1, (e - s) / SR - tt + 0.05)
        third = 3 if root in (45, 40) else 4
        for m in (root + 12, root + 12 + third, root + 19):
            pad[s:e] += np.sin(2 * np.pi * hz(m) * tt) * env * 0.5 + 0.2 * np.sin(4 * np.pi * hz(m) * tt * 1.004) * env
        if b >= 1:
            for q in range(8 if b < len(CHORDS) - 1 else 1):
                bs = s + int(q * BEAT / 2 * SR)
                be = min(n, bs + int((BEAT / 2 if b < len(CHORDS) - 1 else 2.5) * SR))
                bt = np.arange(be - bs) / SR
                bass[bs:be] += (np.sin(2 * np.pi * hz(root - 12) * bt) + 0.3 * np.sin(4 * np.pi * hz(root - 12) * bt)) * np.exp(-bt * 3)
    pad *= 0.05
    bass = np.tanh(bass * 1.2) * 0.28

    # --- drums: big 80s snare, kick, hats (from bar 2; fill on last beat of bar 1)
    drums = np.zeros(n)
    snare_bus = np.zeros(n)

    def kick(at, g=1.0):
        s = int(at * SR)
        kt = np.arange(int(0.35 * SR)) / SR
        fr = 48 + 100 * np.exp(-kt * 28)
        sig = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-kt * 9) * g
        drums[s:s + len(sig)] += sig[:max(0, n - s)]

    def snare(at, g=1.0):
        s = int(at * SR)
        st = np.arange(int(0.3 * SR)) / SR
        sig = (rng.standard_normal(len(st)) * np.exp(-st * 16) * 0.8 + np.sin(2 * np.pi * 190 * st) * np.exp(-st * 22)) * g
        snare_bus[s:s + len(sig)] += sig[:max(0, n - s)]

    for q in range(4):  # tom-ish fill into bar 2
        snare(BAR - BEAT + q * BEAT / 4, 0.4 + 0.15 * q)
    for b in range(1, len(CHORDS)):
        base = b * BAR
        if b == len(CHORDS) - 1:
            kick(base, 1.1)
            snare(base, 1.0)
            break
        for at in (0, 2 * BEAT, 2.5 * BEAT):
            kick(base + at)
        for at in (BEAT, 3 * BEAT):
            snare(base + at)
        for q in range(8):
            s = int((base + q * BEAT / 2) * SR)
            ht = np.arange(int(0.05 * SR)) / SR
            hh = rng.standard_normal(len(ht))
            hh = hh - np.convolve(hh, np.ones(4) / 4, mode="same")
            drums[s:s + len(ht)] += hh * np.exp(-ht * 80) * (0.12 if q % 2 else 0.07)

    # --- reverb (synthetic IR) + delay on the lead
    ir_t = np.arange(int(2.2 * SR)) / SR
    ir_l = rng.standard_normal(len(ir_t)) * np.exp(-ir_t * 2.6)
    ir_r = rng.standard_normal(len(ir_t)) * np.exp(-ir_t * 2.6)
    ir_l[:200] = 0
    ir_r[:260] = 0
    ir_l /= np.sqrt((ir_l ** 2).sum())
    ir_r /= np.sqrt((ir_r ** 2).sum())
    d = int(BEAT * 0.75 * SR)
    delayed = np.zeros(n)
    for k in range(1, 5):
        delayed[d * k:] += lead[:n - d * k] * (0.38 ** k)
    wet_src = lead * 0.9 + delayed + snare_bus * 0.7 + rhythm * 0.3 + pad
    wet_l = fft_convolve(wet_src, ir_l) * 0.55
    wet_r = fft_convolve(wet_src, ir_r) * 0.55

    dry_l = lead + delayed * 0.6 + rhythm * 1.1 + bass + drums + snare_bus * 0.5 + pad
    dry_r = lead + np.roll(delayed, int(0.012 * SR)) * 0.6 + rhythm * 0.9 + bass + drums + snare_bus * 0.5 + pad
    L += dry_l + wet_l
    R += dry_r + wet_r
    fade = np.minimum(1, (TOTAL - t) / 1.2)
    mix = np.stack([L, R], axis=1) * fade[:, None]
    mix /= np.abs(mix).max() / 0.92
    mix = np.tanh(mix * 1.1) / np.tanh(1.1)
    pcm = (mix * 32000).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


# --------------------------------------------------------------- visuals ---
NEON = (255, 60, 190)
CYAN = (70, 230, 255)
INK = (14, 6, 26)


def build_sky():
    ys = np.linspace(0, 1, HORIZON)[:, None]
    top = np.array([12, 4, 40.0])
    mid = np.array([90, 20, 120.0])
    low = np.array([255, 90, 120.0])
    col = np.where(ys < 0.6, top + (mid - top) * (ys / 0.6), mid + (low - mid) * ((ys - 0.6) / 0.4))
    sky = np.repeat(col[:, None, :], W, axis=1)
    img = Image.new("RGBA", (W, H), (8, 2, 18, 255))
    img.paste(Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8)).convert("RGBA"), (0, 0))
    rng = np.random.default_rng(3)
    stars = [(rng.uniform(0, W), rng.uniform(0, HORIZON * 0.55), rng.uniform(1, 3.2), rng.uniform(0, 6.28))
             for _ in range(90)]
    # sun with synthwave stripes
    sun = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cx, cy, r = W // 2, 1150, 330
    grad = np.zeros((2 * r, 2 * r, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:2 * r, 0:2 * r]
    inside = (xx - r) ** 2 + (yy - r) ** 2 <= r * r
    k = (yy / (2 * r))[..., None]
    c = np.array([255, 225, 90]) * (1 - k) + np.array([255, 50, 150]) * k
    grad[..., :3] = c.astype(np.uint8)
    grad[..., 3] = inside * 255
    for i in range(7):  # stripe gaps in the lower half
        y0 = int(r + 40 + i * 42)
        th = 4 + i * 3
        grad[y0:y0 + th, :, 3] = 0
    sun_img = Image.fromarray(grad, "RGBA")
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((cx - r - 90, cy - r - 90, cx + r + 90, cy + r + 90), fill=(255, 80, 160, 120))
    glow = glow.filter(ImageFilter.GaussianBlur(80))
    sun.alpha_composite(glow)
    sun.alpha_composite(sun_img, (cx - r, cy - r))
    return img, sun, stars


def floor_layer(t):
    img = Image.new("RGBA", (W, H - HORIZON), (0, 0, 0, 0))
    a = np.linspace(0, 1, H - HORIZON)[:, None]
    base = np.array([40, 8, 60.0]) * (1 - a) + np.array([8, 2, 18.0]) * a
    arr = np.repeat(base[:, None, :], W, axis=1).astype(np.uint8)
    img = Image.fromarray(arr).convert("RGBA")
    d = ImageDraw.Draw(img)
    hgt = H - HORIZON
    speed = t * 0.6
    for i in range(14):
        z = ((i + speed) % 14) / 14
        y = hgt * z ** 2.3
        alpha = int(60 + 180 * z)
        d.line((0, y, W, y), fill=NEON + (alpha,), width=max(2, int(1 + 5 * z)))
    for k in range(-10, 11):
        x_bot = W / 2 + k * 230
        d.line((W / 2 + k * 18, 0, x_bot, hgt), fill=NEON + (150,), width=3)
    d.line((0, 1, W, 1), fill=(255, 150, 220, 255), width=4)
    return img


def rot(B, u, v, ang):
    du = (math.cos(ang), math.sin(ang))
    pv = (-du[1], du[0])
    return (B[0] + u * du[0] + v * pv[0], B[1] + u * du[1] + v * pv[1])


def ellipse_pts(B, cu, rx, ry, ang, n=40):
    return [rot(B, cu + rx * math.cos(a), ry * math.sin(a), ang)
            for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]


def limb(d, pts, w, fill):
    for a, b in zip(pts, pts[1:]):
        d.line((*a, *b), fill=fill, width=w)
    for p in pts:
        d.ellipse((p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2), fill=fill)


def draw_guitarist(t, state):
    """Returns (figure RGBA layer, mask L) for time t."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    beat_ph = (t / BEAT) % 1
    bob = 10 * (1 - math.cos(2 * math.pi * beat_ph)) / 2 if t > BAR else 3 * math.sin(t * 2)
    oy = bob
    ink = INK + (255,)

    # legs + shoes
    d.polygon([(455, 1250 + oy), (545, 1250 + oy), (452, 1790), (372, 1790)], fill=ink)
    d.polygon([(535, 1250 + oy), (625, 1250 + oy), (708, 1790), (628, 1790)], fill=ink)
    d.ellipse((340, 1765, 470, 1815), fill=ink)
    d.ellipse((615, 1765, 745, 1815), fill=ink)
    # torso, shoulders, neck
    d.polygon([(400, 885 + oy), (680, 885 + oy), (668, 980 + oy), (648, 1100 + oy), (640, 1275 + oy),
               (440, 1275 + oy), (432, 1100 + oy), (412, 980 + oy)], fill=ink)
    for x in (430, 650):
        d.ellipse((x - 55, 860 + oy, x + 55, 970 + oy), fill=ink)
    d.rectangle((508, 820 + oy, 572, 900 + oy), fill=ink)
    # hooded head, slight nod on the beat
    nod = 6 * math.sin(2 * math.pi * beat_ph) if t > BAR else 0
    hx, hy = 540 + nod * 0.3, 752 + oy + abs(nod) * 0.5
    d.ellipse((hx - 74, hy - 98, hx + 74, hy + 70), fill=ink)
    d.polygon([(hx - 72, hy - 10), (hx + 72, hy - 10), (hx + 95, hy + 135), (hx - 95, hy + 135)], fill=ink)
    d.ellipse((hx - 22, hy - 118, hx + 22, hy - 80), fill=ink)  # hood tip

    # guitar
    ang = math.radians(180 + 27) + 0.03 * math.sin(t * 1.3)
    B = (585, 1160 + oy)
    body = (32, 12, 48, 255)
    d.polygon(ellipse_pts(B, -40, 150, 125, ang), fill=body, outline=NEON + (255,), width=5)
    d.polygon(ellipse_pts(B, 70, 105, 95, ang), fill=body)
    neck = [rot(B, 120, -17, ang), rot(B, 470, -13, ang), rot(B, 470, 13, ang), rot(B, 120, 17, ang)]
    d.polygon(neck, fill=body, outline=NEON + (200,), width=3)
    head = [rot(B, 470, -22, ang), rot(B, 560, -28, ang), rot(B, 565, 20, ang), rot(B, 470, 22, ang)]
    d.polygon(head, fill=body, outline=NEON + (220,), width=3)
    # strings vibrate after each pick
    vib = state["vib"]
    for s in range(4):
        v0 = -9 + s * 6
        wob = vib * 3 * math.sin(t * 90 + s)
        a, b = rot(B, -70, v0 + wob, ang), rot(B, 470, v0 * 0.7, ang)
        d.line((*a, *b), fill=CYAN + (int(110 + 120 * vib),), width=2)
    # pickups glow
    for u in (-10, 40):
        p = [rot(B, u - 8, -40, ang), rot(B, u + 8, -40, ang), rot(B, u + 8, 40, ang), rot(B, u - 8, 40, ang)]
        d.polygon(p, fill=(60, 20, 80, 255))

    # fretting arm: hand slides along the neck with the pitch
    fu = 440 - state["fret"] * 280
    H1 = rot(B, fu, 26, ang)
    S1 = (420, 905 + oy)
    E1 = ((S1[0] + H1[0]) / 2 - 60, (S1[1] + H1[1]) / 2 + 95)
    limb(d, [S1, E1, H1], 52, ink)
    d.ellipse((H1[0] - 32, H1[1] - 32, H1[0] + 32, H1[1] + 32), fill=ink)
    # picking arm: strums across the strings on every note
    pk = state["pick"]
    H2 = rot(B, 10, -60 + pk * 70, ang)
    S2 = (662, 905 + oy)
    E2 = (775 + pk * 8, 1095 + oy - pk * 15)
    limb(d, [S2, E2, H2], 56, ink)
    d.ellipse((H2[0] - 34, H2[1] - 34, H2[0] + 34, H2[1] + 34), fill=ink)
    return lay


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "output", "08-silhouette-guitar.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    wav = out + ".wav"
    render_audio(wav)

    sky, sun, stars = build_sky()
    notes = lead_notes()
    onsets = sorted([q * BEAT / 2 for q in range(len(INTRO_ARP))] + [n[0] for n in notes])
    title = text_block("LATE NIGHT SOLO", 104, (255, 255, 255), 960)
    sub = pill("original track", font(FONT_BOLD, 48), (30, 10, 40), (255, 210, 120, 255))
    brand = text_block("WONDERING THE HORIZON", 40, (255, 220, 240), 900, path=FONT_BOLD)
    cta = text_block("Follow for more", 96, (255, 255, 255), 880)
    guitar_emoji = emoji_img("🎸", 130)

    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out,
    ], stdin=subprocess.PIPE)

    fret = 0.4
    nframes = int(TOTAL * FPS)
    for fi in range(nframes):
        t = fi / FPS
        # animation state from the note list
        cur = [nt for nt in notes if nt[0] <= t < nt[0] + nt[1]]
        target = (cur[0][2] - 66) / 22 if cur else (0.15 if t < BAR else fret)
        fret += (min(1, max(0, target)) - fret) * 0.35
        past = [o for o in onsets if o <= t]
        since = t - past[-1] if past else 9
        k = len(past)
        pick = (1 if k % 2 else -1) * math.exp(-since * 10) * 0.9 + 0.1 * math.sin(t * 3)
        vib = math.exp(-since * 3)
        kick_pulse = math.exp(-((t - BAR) % (2 * BEAT)) * 5) if t > BAR else 0

        frame = sky.copy()
        dd = ImageDraw.Draw(frame)
        for sx, sy, sr, ph in stars:
            a = int(120 + 120 * math.sin(t * 2 + ph))
            dd.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(255, 240, 255, a))
        frame.alpha_composite(sun)
        frame.alpha_composite(floor_layer(t), (0, HORIZON))

        fig = draw_guitarist(t, {"fret": fret, "pick": pick, "vib": vib})
        mask = fig.getchannel("A").resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(9)).resize((W, H))
        halo = Image.new("RGBA", (W, H), (255, 120, 210, 0))
        halo.putalpha(mask.point(lambda v: int(min(255, v * (1.1 + 0.4 * kick_pulse)))))
        frame.alpha_composite(halo)
        frame.alpha_composite(fig)

        d = ImageDraw.Draw(frame)
        d.rounded_rectangle((60, 120, W - 60, 132), radius=6, fill=(255, 255, 255, 70))
        d.rounded_rectangle((60, 120, 60 + (W - 120) * (t / TOTAL), 132), radius=6, fill=(255, 210, 120, 255))
        paste_center(frame, brand, W / 2, 200, 1, 0.85)
        if t < 3.4:
            a = min(1, t / 0.4) * (1 - ease_out((t - 3.0) / 0.4))
            paste_center(frame, title, W / 2, 420, 0.8 + 0.2 * ease_back(t / 0.6), a)
            paste_center(frame, sub, W / 2, 420 + title.height / 2 + 40, ease_back((t - 0.4) / 0.4), a)
        if t > TOTAL - 3.2:
            lt = t - (TOTAL - 3.2)
            paste_center(frame, cta, W / 2, 360, 0.8 + 0.2 * ease_back(lt / 0.5), min(1, lt / 0.3))
            paste_center(frame, guitar_emoji, W / 2, 500 + 8 * math.sin(lt * 5), ease_back((lt - 0.3) / 0.4), 1)
        assert frame.size == (W, H), frame.size
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    print(f"✓ {out} ({TOTAL:.1f}s)")


if __name__ == "__main__":
    main()
