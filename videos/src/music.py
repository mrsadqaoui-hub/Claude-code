"""Synthesize a calm, upbeat 32s backing track (chord pad + plucks + soft kick) as WAV."""
import numpy as np, wave, sys
SR = 44100; DUR = float(sys.argv[2]); BPM = 100
t = np.arange(int(SR * DUR)) / SR
out = np.zeros_like(t)
def note(f): return 440 * 2 ** ((f - 69) / 12)
chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]  # Am F C G
bar = 4 * 60 / BPM
for i in range(int(DUR / bar) + 1):
    ch = chords[i % 4]; s = i * bar
    m = (t >= s) & (t < s + bar)
    tt = t[m] - s
    env = np.minimum(1, tt / 0.4) * np.minimum(1, (bar - tt) / 0.4)
    for n in ch:
        out[m] += 0.05 * env * (np.sin(2 * np.pi * note(n) * tt) + 0.3 * np.sin(2 * np.pi * note(n + 12) * tt))
beat = 60 / BPM
for k in range(int(DUR / (beat / 2))):
    s = k * beat / 2; i0 = int(s * SR); L = int(0.5 * SR)
    seg = np.arange(min(L, len(t) - i0)) / SR
    ch = chords[int(s / bar) % 4]; n = ch[k % 3] + 24
    out[i0:i0 + len(seg)] += 0.035 * np.exp(-seg * 7) * np.sin(2 * np.pi * note(n) * seg)
    if k % 2 == 0 and s > 1.5:  # soft kick on beats
        f = 50 + 90 * np.exp(-seg * 30)
        out[i0:i0 + len(seg)] += 0.12 * np.exp(-seg * 12) * np.sin(2 * np.pi * np.cumsum(f) / SR)
fade = np.minimum(1, t / 1.0) * np.minimum(1, (DUR - t) / 2.0)
out = np.clip(out * fade / max(1e-9, np.abs(out).max()) * 0.6, -1, 1)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((out * 32767).astype(np.int16).tobytes())
print("ok")
