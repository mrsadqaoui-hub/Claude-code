"""Original, copyright-free soundtracks for the reels.

Every track is composed here from scratch (chords, bass, melody, drums) and
rendered with FluidSynth through the FluidR3 General MIDI soundfont (MIT
licence), so the channel owns the music outright: no Content ID claims.

    soundtrack(path, dur, cuts, style)   # same call as reel_maker.soundtrack

Styles:
  cinematic  strings, piano ostinato, horns, timpani/toms (adventure, jumps)
  chill      lo-fi: Rhodes 7th chords, swung brush kit, bass, nylon guitar
  ambient    warm pad, slow piano arps, celesta sparkles (scenic, golden hour)
  hype       128 BPM: synth bass, saw lead, four-on-the-floor, claps
Old names map over: "epic" -> cinematic.

Needs: apt-get install fluidsynth fluid-soundfont-gm ; pip install mido
"""

import os
import random
import subprocess
import tempfile

import mido

SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
PPQ = 480
NOTE = {"C": 0, "Db": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "Gb": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}
QUAL = {"": [0, 4, 7], "m": [0, 3, 7], "maj7": [0, 4, 7, 11], "m7": [0, 3, 7, 10], "7": [0, 4, 7, 10],
        "maj9": [0, 4, 7, 11, 14], "m9": [0, 3, 7, 10, 14], "sus2": [0, 2, 7], "sus4": [0, 5, 7], "add9": [0, 4, 7, 14]}

STYLES = {
    "cinematic": {"bpm": 90, "chords": ["Dm", "Bb", "F", "C"], "alt": ["Dm", "Bb", "Gm", "A"]},
    "chill": {"bpm": 80, "chords": ["Fmaj7", "Em7", "Dm7", "Cmaj7"], "alt": ["Bbmaj7", "Am7", "Dm9", "Cmaj7"]},
    "ambient": {"bpm": 70, "chords": ["Cmaj9", "Am7", "Fmaj7", "Gsus4"], "alt": ["Cadd9", "Em7", "Fmaj7", "G"]},
    "synthwave": {"bpm": 100, "chords": ["Am", "F", "C", "G"], "alt": ["Dm", "F", "Am", "E"]},
    "hype": {"bpm": 128, "chords": ["Am", "F", "C", "G"], "alt": ["Am", "F", "C", "E"]},
}
ALIASES = {"epic": "cinematic"}


def chord(name, octave=4):
    root = name[:2] if len(name) > 1 and name[1] == "b" else name[:1]
    return [12 * (octave + 1) + NOTE[root] + i for i in QUAL[name[len(root):]]]


class Song:
    def __init__(self, bpm):
        self.bpm, self.ev = bpm, []  # (tick, order, msg)

    def t(self, beats):
        return int(round(beats * PPQ))

    def prog(self, ch, program, vol=100, pan=64, reverb=60):
        for c, v in ((7, vol), (10, pan), (91, reverb), (93, 20)):
            self.ev.append((0, 0, mido.Message("control_change", channel=ch, control=c, value=v)))
        if ch != 9:
            self.ev.append((0, 0, mido.Message("program_change", channel=ch, program=program)))

    def note(self, ch, pitch, start, length, vel):
        vel = max(1, min(127, int(vel)))
        self.ev.append((self.t(start), 2, mido.Message("note_on", channel=ch, note=pitch, velocity=vel)))
        self.ev.append((self.t(start + length), 1, mido.Message("note_off", channel=ch, note=pitch, velocity=0)))

    def cc(self, ch, ctl, val, at):
        self.ev.append((self.t(at), 0, mido.Message("control_change", channel=ch, control=ctl, value=int(val))))

    def save(self, path):
        mid = mido.MidiFile(ticks_per_beat=PPQ)
        tr = mido.MidiTrack()
        mid.tracks.append(tr)
        tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(self.bpm)))
        last = 0
        for tick, _, msg in sorted(self.ev, key=lambda e: (e[0], e[1])):
            tr.append(msg.copy(time=tick - last))
            last = tick
        mid.save(path)


def melody_bars(rng, chords, octave, rhythm):
    """A 2-bar motif built on chord tones, repeated with a varied ending: memorable, not random noise."""
    def bar(ch_name, prev, vary):
        tones = sorted({p + 12 * k for p in chord(ch_name, octave) for k in (0, 1)})
        out = []
        for i, (pos, ln) in enumerate(rhythm):
            cand = sorted(tones, key=lambda p: abs(p - prev))[:3]
            p = cand[0] if (i % 2 == 0 and not vary) else rng.choice(cand)
            out.append((pos, ln, p))
            prev = p
        return out, prev
    bars, prev = [], chord(chords[0], octave)[-1]
    for i, c in enumerate(chords):
        b, prev = bar(c, prev, vary=(i % 4 == 3))
        bars.append(b)
    return bars


def compose(style, dur, cuts, seed=7):
    st = STYLES[style]
    bpm = st["bpm"]
    spb = 60.0 / bpm
    nbars = int(dur / (4 * spb)) + 2
    rng = random.Random(seed)
    s = Song(bpm)
    seq = [(st["chords"] if (b // 4) % 2 == 0 else st["alt"])[b % 4] for b in range(nbars)]
    cut_beats = [c / spb for c in cuts]

    if style == "cinematic":
        s.prog(0, 48, 105, 54, 80)   # strings
        s.prog(1, 0, 92, 78, 50)     # piano
        s.prog(2, 42, 105, 50, 50)   # cello
        s.prog(3, 60, 95, 70, 80)    # french horn
        s.prog(4, 47, 110, 64, 60)   # timpani
        s.prog(9, 0, 110, 64, 40)
        mel = melody_bars(rng, seq, 5, [(0, 1.5), (1.5, 0.5), (2, 2)])
        for b, c in enumerate(seq):
            x = 4 * b
            grow = min(1.0, 0.55 + b * 0.09)
            for p in chord(c, 3):
                s.note(0, p, x, 4, 70 * grow + 20)
            s.note(2, chord(c, 2)[0], x, 4, 95)
            arp = chord(c, 4) + [chord(c, 5)[0]]
            for k in range(8):
                s.note(1, arp[[0, 1, 2, 3, 2, 1, 2, 3][k]], x + 0.5 * k, 0.45, 72 + (12 if k == 0 else 0))
            if b >= 2:
                for pos, ln, p in mel[b]:
                    s.note(3, p - 12, x + pos, ln, 88)
            s.note(4, chord(c, 2)[0], x, 1, 100)
            if b >= 1:
                for beat, d, v in ((0, 36, 115), (1.5, 41, 90), (2, 36, 110), (3, 45, 95), (3.5, 43, 100)):
                    s.note(9, d, x + beat, 0.4, v * grow)
        for i, cb in enumerate(cut_beats):  # deep hits on cuts; soft cymbal only every 3rd
            s.note(9, 36, cb, 0.5, 120)
            s.note(4, chord(seq[min(int(cb // 4), nbars - 1)], 2)[0], cb, 1, 115)
            if i % 3 == 0:
                s.note(9, 52, cb, 1, 55)

    elif style == "chill":
        s.prog(0, 4, 100, 60, 70)    # rhodes
        s.prog(1, 33, 105, 64, 30)   # fingered bass
        s.prog(2, 24, 92, 76, 70)    # nylon guitar
        s.prog(9, 0, 95, 64, 40)
        mel = melody_bars(rng, seq, 5, [(0.5, 0.5), (1, 1), (2.5, 0.5), (3, 1)])
        sw = 0.17  # swing
        for b, c in enumerate(seq):
            x = 4 * b
            for beat, ln in ((0, 1.6), (2.5 + sw * 0.5, 1.4)):
                for j, p in enumerate(chord(c, 3)[1:] + [chord(c, 4)[0]]):
                    s.note(0, p, x + beat + 0.02 * j, ln, 62 + rng.randint(-6, 6))
            r = chord(c, 2)[0]
            for beat, p, ln in ((0, r, 1.4), (1.5 + sw * 0.5, r, 0.4), (2.5, r + 7, 0.9), (3.5 + sw * 0.5, r + 12, 0.4)):
                s.note(1, p, x + beat, ln, 92)
            if b >= 1:
                for pos, ln, p in mel[b]:
                    s.note(2, p, x + pos, ln, 80)
            for k in range(8):
                off = sw * 0.5 if k % 2 else 0
                s.note(9, 42, x + 0.5 * k + off, 0.2, 48 + (14 if k % 2 == 0 else 0) + rng.randint(-6, 6))
            s.note(9, 36, x, 0.4, 92)
            s.note(9, 36, x + 2.5 + sw * 0.5, 0.4, 76)
            s.note(9, 38, x + 1, 0.3, 58)
            s.note(9, 38, x + 3, 0.3, 62)

    elif style == "ambient":
        s.prog(0, 89, 92, 64, 110)   # warm pad
        s.prog(1, 0, 96, 70, 95)     # piano
        s.prog(2, 8, 70, 84, 120)    # celesta
        s.prog(3, 48, 80, 44, 100)   # soft strings bass
        for b, c in enumerate(seq):
            x = 4 * b
            for p in chord(c, 3):
                s.note(0, p, x, 4.2, 70)
            s.note(3, chord(c, 2)[0], x, 4, 72)
            arp = chord(c, 4)
            pat = [0, 2, 1, 3 % len(arp), 2, 1]
            for k, i in enumerate(pat):
                s.note(1, arp[i % len(arp)], x + k * (4 / 6), 1.4, 64 + (10 if k == 0 else 0) + rng.randint(-4, 4))
            if b % 2 == 1:
                top = chord(c, 6)
                s.note(2, rng.choice(top[1:]), x + 2.5, 1.5, 60)
        for cb in cut_beats:
            s.note(2, chord(seq[min(int(cb // 4), nbars - 1)], 6)[0], cb, 1.5, 55)

    elif style == "synthwave":
        s.prog(0, 38, 112, 64, 30)   # synth bass, driving 8ths
        s.prog(1, 90, 88, 40, 110)   # polysynth pad
        s.prog(2, 81, 86, 84, 90)    # saw lead
        s.prog(3, 98, 62, 64, 120)   # crystal arp sparkle
        s.prog(9, 0, 112, 64, 70)    # big reverb drums
        mel = melody_bars(rng, seq, 5, [(0, 1), (1, 0.5), (1.5, 1), (2.5, 0.5), (3, 1)])
        for b, c in enumerate(seq):
            x = 4 * b
            for p in chord(c, 4):
                s.note(1, p, x, 4, 64)
            r = chord(c, 2)[0]
            for k in range(8):
                s.note(0, r + (12 if k % 4 == 3 else 0), x + 0.5 * k, 0.42, 96 + (14 if k % 2 == 0 else 0))
            arp = chord(c, 5)
            for k in range(16):
                s.note(3, arp[k % len(arp)], x + 0.25 * k, 0.2, 44 + (12 if k % 4 == 0 else 0))
            if b >= 2:
                for pos, ln, p in mel[b]:
                    s.note(2, p, x + pos, ln * 0.95, 84)
            for k in range(4):
                s.note(9, 36, x + k, 0.3, 112 if k % 2 == 0 else 96)
                s.note(9, 42, x + k + 0.5, 0.2, 60)
            s.note(9, 38, x + 1, 0.4, 108)
            s.note(9, 38, x + 3, 0.4, 108)
            s.note(9, 39, x + 3, 0.4, 70)
            if b % 4 == 3:
                for k, d in enumerate((50, 48, 45, 43)):
                    s.note(9, d, x + 3 + 0.25 * k, 0.25, 96)

    else:  # hype
        s.prog(0, 38, 112, 64, 20)   # synth bass
        s.prog(1, 81, 92, 70, 60)    # saw lead
        s.prog(2, 89, 72, 50, 90)    # pad
        s.prog(9, 0, 115, 64, 30)
        mel = melody_bars(rng, seq, 5, [(0, 0.5), (0.75, 0.5), (1.5, 0.5), (2, 0.75), (3, 0.5), (3.5, 0.5)])
        for b, c in enumerate(seq):
            x = 4 * b
            for p in chord(c, 4):
                s.note(2, p, x, 4, 60)
            r = chord(c, 1)[0]
            for k in range(8):
                s.note(0, r + (12 if k % 2 else 0), x + 0.5 * k, 0.4, 100)
            if b >= 2:
                for pos, ln, p in mel[b]:
                    s.note(1, p, x + pos, ln * 0.9, 90)
            for k in range(4):
                s.note(9, 36, x + k, 0.3, 120)
                s.note(9, 46, x + k + 0.5, 0.3, 70)
            s.note(9, 39, x + 1, 0.3, 100)
            s.note(9, 39, x + 3, 0.3, 100)
        for i, cb in enumerate(cut_beats):
            if i % 2 == 0:
                s.note(9, 49, cb, 1, 70)
    return s


def soundtrack(path, dur, cuts=(), style="cinematic", seed=7):
    style = ALIASES.get(style, style)
    with tempfile.TemporaryDirectory() as td:
        mid, raw = os.path.join(td, "m.mid"), os.path.join(td, "m.wav")
        compose(style, dur, list(cuts), seed).save(mid)
        subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.8", "-r", "44100", "-F", raw, SF2, mid],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        fo = max(0.0, dur - 1.5)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-af",
                        f"atrim=0:{dur},afade=t=in:d=0.15,afade=t=out:st={fo}:d=1.5,"
                        "highpass=f=30,loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "2", path],
                       check=True)
    return path


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for st in STYLES:
        print(soundtrack(os.path.join(out, f"demo-{st}.wav"), 16, [4, 8, 12], st))


def energy_track(path, dur, cuts, drop_at, bpm=128, seed=4):
    """High-energy track built around a video: snare-roll build, a drop exactly at `drop_at`
    seconds, orchestra hits + crash on every cut, lead lifts an octave for the final section."""
    spb = 60.0 / bpm
    lead_in = 8                                # beats of build before the drop
    shift = lead_in * spb - drop_at            # seconds trimmed from the front so the drop lands on time
    total_beats = int((dur + shift) / spb) + 8
    rng = random.Random(seed)
    s = Song(bpm)
    s.prog(0, 38, 112, 64, 25)    # synth bass
    s.prog(1, 81, 96, 70, 55)     # saw lead
    s.prog(2, 48, 100, 50, 70)    # strings
    s.prog(3, 55, 100, 64, 70)    # orchestra hit
    s.prog(4, 91, 70, 64, 90)     # pad
    s.prog(5, 47, 110, 64, 50)    # timpani
    s.prog(9, 0, 118, 64, 35)
    prog = ["Am", "F", "C", "G"]
    t_beat = lambda sec: (sec + shift) / spb
    last = t_beat(cuts[-1]) if cuts else total_beats
    # build: pad + rising notes + accelerating snare roll
    for p in chord("Am", 4):
        s.note(4, p, 0, lead_in, 70)
    for k, p in enumerate([57, 60, 64, 67, 69, 72, 76, 79]):
        s.note(1, p, k, 0.9, 60 + 5 * k)
    for k in range(16):
        s.note(9, 38, 4 + k * 0.25, 0.2, 50 + 4 * k)
    for k in range(4):
        s.note(9, 38, 7 + k * 0.25, 0.12, 110)
    mel = melody_bars(rng, prog * 4, 5, [(0, 0.75), (0.75, 0.75), (1.5, 0.5), (2, 1), (3, 0.5), (3.5, 0.5)])
    b = 0
    x = lead_in
    while x < total_beats:
        c = prog[b % 4]
        lift = 12 if x >= last - 0.01 else 0
        for p in chord(c, 3):
            for k in (0, 1.5, 3):              # string stabs, syncopated
                s.note(2, p, x + k, 0.45, 92)
        r = chord(c, 1)[0]
        for k in range(8):                      # pumping offbeat bass octaves
            s.note(0, r + (12 if k % 2 else 0), x + 0.5 * k, 0.38, 108 if k % 2 else 88)
        for pos, ln, p in mel[b % len(mel)]:
            s.note(1, p + lift, x + pos, ln * 0.9, 96)
        for k in range(4):
            s.note(9, 36, x + k, 0.3, 122)
            s.note(9, 46, x + k + 0.5, 0.25, 78)
        for k in range(16):
            s.note(9, 42, x + 0.25 * k, 0.1, 42 + (20 if k % 2 == 0 else 0))
        s.note(9, 39, x + 1, 0.3, 112)
        s.note(9, 39, x + 3, 0.3, 112)
        if b % 2 == 1:
            for k, d in enumerate((48, 47, 45, 43)):
                s.note(9, d, x + 3 + 0.25 * k, 0.25, 100)
        x += 4
        b += 1
    for cb in [lead_in] + [t_beat(c) for c in cuts]:
        s.note(3, 57, cb, 1, 115)
        s.note(3, 45, cb, 1, 115)
        s.note(5, 45, cb, 1, 120)
        s.note(9, 49, cb, 1.5, 88)
        s.note(9, 36, cb, 0.4, 127)
    with tempfile.TemporaryDirectory() as td:
        mid, raw = os.path.join(td, "m.mid"), os.path.join(td, "m.wav")
        s.save(mid)
        subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.8", "-r", "44100", "-F", raw, SF2, mid],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        fo = max(0.0, dur - 1.2)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-af",
                        f"atrim={shift}:{shift + dur},asetpts=PTS-STARTPTS,afade=t=in:d=0.05,afade=t=out:st={fo}:d=1.2,"
                        "highpass=f=35,acompressor=threshold=0.25:ratio=3:attack=5:release=80,"
                        "loudnorm=I=-12:TP=-1.0:LRA=8", "-ar", "44100", "-ac", "2", path], check=True)
    return path
