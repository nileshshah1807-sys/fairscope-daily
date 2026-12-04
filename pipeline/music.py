"""Synthesize an upbeat background track (original, copyright-free) to music.wav: music.py [seconds, default 46]."""
import sys
import wave
from pathlib import Path

import numpy as np

SR, BPM, LENGTH = 44100, 112, float(sys.argv[1]) if len(sys.argv) > 1 else 46.0
beat = 60 / BPM
n = int(SR * LENGTH)
t = np.arange(n) / SR
mix_l, mix_r = np.zeros(n), np.zeros(n)
rng = np.random.default_rng(7)


def note(freq):
    return 440 * 2 ** ((freq - 69) / 12)


def place(signal, start, pan=0.0, gain=1.0):
    i = int(start * SR)
    if i >= n:
        return
    signal = signal[: n - i] * gain
    mix_l[i:i + len(signal)] += signal * (1 - pan) / 2 * 2 ** .5
    mix_r[i:i + len(signal)] += signal * (1 + pan) / 2 * 2 ** .5


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for k, v in enumerate(x):
        acc = (1 - a) * v + a * acc
        y[k] = acc
    return y


def kick():
    d = np.arange(int(.35 * SR)) / SR
    return np.sin(2 * np.pi * (45 * d + 90 * (1 - np.exp(-d * 30)) / 30)) * np.exp(-d * 9)


def clap():
    d = np.arange(int(.22 * SR)) / SR
    noise = rng.standard_normal(len(d))
    return (noise - lowpass(noise, 900)) * np.exp(-d * 22) * .55


def hat(open_=False):
    d = np.arange(int((.18 if open_ else .05) * SR)) / SR
    noise = rng.standard_normal(len(d))
    return (noise - lowpass(noise, 7000)) * np.exp(-d * (14 if open_ else 70)) * .22


def pad(midis, dur):
    d = np.arange(int(dur * SR)) / SR
    wave_ = sum(((d * note(m) * (1 + det)) % 1 * 2 - 1) for m in midis for det in (-.004, .004))
    env = np.minimum(1, d / .25) * np.minimum(1, (dur - d) / .3)
    return lowpass(wave_ / (2 * len(midis)), 1800) * env


def pluck(midi, dur=.3):
    d = np.arange(int(dur * SR)) / SR
    tri = 2 * np.abs(2 * ((d * note(midi)) % 1) - 1) - 1
    return tri * np.exp(-d * 9)


def bass(midi, dur):
    d = np.arange(int(dur * SR)) / SR
    s = np.sin(2 * np.pi * note(midi) * d) + .3 * np.sin(4 * np.pi * note(midi) * d)
    return np.tanh(1.5 * s) * np.minimum(1, d / .01) * np.exp(-d * 3)


# C  G  Am  F  (one chord per bar), bright pop progression
chords = [(60, 64, 67), (55, 59, 62), (57, 60, 64), (53, 57, 60)]
bar = 4 * beat
bars = int(LENGTH / bar) + 1
pad_cache = {c: pad([m for m in c], bar) for c in chords}
pluck_cache = {}
for b in range(bars):
    start, chord = b * bar, chords[b % 4]
    place(pad_cache[chord], start, 0, .30)
    drums = b >= 1 and start < LENGTH - bar  # intro bar and outro bar without drums
    for i in range(8):
        s = start + i * beat / 2
        place(bass(chord[0] - 24, beat / 2), s, 0, .34 if drums else .18)
        arp = [chord[0] + 12, chord[1] + 12, chord[2] + 12, chord[1] + 24][i % 4]
        pluck_cache.setdefault(arp, pluck(arp))
        place(pluck_cache[arp], s, -.5 if i % 2 else .5, .16)
        if drums:
            place(hat(open_=i % 4 == 3), s + (0 if i % 2 == 0 else .02), .3, 1)
    if drums:
        for k in range(4):
            place(kick(), start + k * beat, 0, .9)
        for k in (1, 3):
            place(clap(), start + k * beat, 0, 1)

# sidechain-style duck on every beat for a modern pumping feel, then fades and normalize
phase = (t % beat) / beat
duck = 1 - .35 * np.exp(-phase * 7) * (t > bar)
fade = np.minimum(1, t / 1.0) * np.minimum(1, (LENGTH - t) / 2.5)
stereo = np.stack([mix_l * duck * fade, mix_r * duck * fade], axis=1)
stereo = np.tanh(stereo / np.abs(stereo).max() * 1.2) * .89
with wave.open(str(Path(__file__).resolve().parent / "music.wav"), "wb") as out:
    out.setnchannels(2)
    out.setsampwidth(2)
    out.setframerate(SR)
    out.writeframes((stereo * 32767).astype("<i2").tobytes())
print("music.wav written")
