#!/usr/bin/env python3
"""Renders every sound of Assets/Data/sounds.json with code (AUDIO.md 7). No samples, no downloads.

    python tools/audio/synth.py [--only PREFIX] [--force] [--ffmpeg PATH]

Each event lists layers: {"r": recipe, "db": gain, "at": seconds, ...parameters}. Variants differ only by their seed, which
comes from the id, so a render can be repeated. A clip is rendered again when its layers changed (Logs/synth_cache.json).
Needs numpy, scipy and an ffmpeg with libvorbis.
"""
import argparse
import hashlib
import inspect
import json
import os
import shutil
import subprocess
import sys

import numpy as np
from scipy import signal

SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "Assets", "Audio")
VERSION = 1  # raise it when a recipe changes, so that every clip is made again


# ------------------------------------------------------------------ building blocks
def n(seconds):
    return max(1, int(seconds * SR))


def t(seconds):
    return np.arange(n(seconds)) / SR


def env(seconds, attack, decay):
    """Linear attack, exponential decay that reaches -60 dB after `decay` seconds."""
    x = t(seconds)
    e = np.minimum(x / max(attack, 1e-4), 1) * np.exp(-np.maximum(x - attack, 0) * 6.9 / max(decay, 1e-3))
    fade = min(len(e), n(0.005))
    e[-fade:] *= np.linspace(1, 0, fade)
    return e


def swell(seconds, up=0.3, down=0.3):
    e = np.ones(n(seconds))
    a, b = n(seconds * up), n(seconds * down)
    e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    e[-b:] *= np.sin(np.linspace(np.pi / 2, 0, b)) ** 2
    return e


def white(rng, seconds):
    return rng.standard_normal(n(seconds))


def coloured(rng, seconds, power):
    """power 1 = pink, 2 = brown."""
    count = n(seconds)
    f = np.fft.rfft(rng.standard_normal(count))
    k = np.fft.rfftfreq(count, 1 / SR)
    k[0] = k[1] if count > 2 else 1
    f *= np.maximum(k, 20) ** (-power / 2)
    x = np.fft.irfft(f, count)
    return x / (np.abs(x).max() + 1e-9)


def band(x, lo=None, hi=None, order=2):
    if lo and hi:
        sos = signal.butter(order, [lo, min(hi, SR * 0.45)], "bandpass", fs=SR, output="sos")
    elif lo:
        sos = signal.butter(order, lo, "highpass", fs=SR, output="sos")
    elif hi:
        sos = signal.butter(order, min(hi, SR * 0.45), "lowpass", fs=SR, output="sos")
    else:
        return x
    return signal.sosfilt(sos, x)


def peak(x, f, q):
    b, a = signal.iirpeak(min(f, SR * 0.45), q, fs=SR)
    return signal.lfilter(b, a, x)


def swept(x, freqs, q=2.0):
    """State variable band-pass whose centre follows `freqs`, in blocks (cheap and good enough for noise)."""
    out = np.zeros_like(x)
    block = 512
    for i in range(0, len(x), block):
        start = max(0, i - block * 2)
        f = float(freqs[min(i, len(freqs) - 1)])
        y = band(x[start:i + block * 2], max(30, f / (1 + 0.5 / q)), f * (1 + 0.5 / q))
        part = y[i - start:i - start + 2 * block]
        w = np.hanning(2 * block)[:len(part)]
        out[i:i + len(part)] += part * w
    return out


def saw(f, seconds, rng=None):
    f = np.broadcast_to(f, n(seconds))
    phase = np.cumsum(f) / SR + (rng.random() if rng else 0)
    x = np.zeros(n(seconds))
    for k in range(1, 24):
        if k * f.max() > 12000:
            break
        x += np.sin(2 * np.pi * k * phase) / k
    return x * 0.6


def sine(f, seconds):
    return np.sin(2 * np.pi * np.cumsum(np.broadcast_to(f, n(seconds))) / SR)


def norm(x, to=0.9):
    m = np.abs(x).max()
    return x if m < 1e-9 else x * (to / m)


def room(rng, x, seconds, wet=0.35, hi=4000):
    """Exponentially decaying noise as an impulse response."""
    ir = band(white(rng, seconds) * np.exp(-t(seconds) * 6.9 / seconds), 120, hi)
    y = signal.fftconvolve(x, ir)
    y = norm(y, np.abs(x).max())
    y[:len(x)] = y[:len(x)] * wet + x
    y[len(x):] *= wet
    return y


def mix(parts):
    out = np.zeros(max(at + len(x) for at, x in parts))
    for at, x in parts:
        out[at:at + len(x)] += x
    return out


VOWELS = {"a": (700, 1220, 2600), "e": (480, 1900, 2500), "i": (300, 2300, 3000), "o": (450, 850, 2400), "u": (300, 870, 2240)}


def formants(x, vowel, shift=1.0, q=7):
    return sum(peak(x, f * shift, q) * g for f, g in zip(VOWELS[vowel], (1, 0.6, 0.3)))


# ------------------------------------------------------------------ recipes: hits, air, fire, water
def noise(rng, dur=0.3, attack=0.002, decay=None, lo=None, hi=None, colour=0, f0=None, f1=None, q=2.0):
    x = white(rng, dur) if colour == 0 else coloured(rng, dur, colour)
    if f0:
        x = swept(x, np.geomspace(f0, f1 or f0, n(dur)), q)
    else:
        x = band(x, lo, hi)
    return norm(x) * env(dur, attack, decay or dur)


def tone(rng, f0=440, f1=None, dur=0.3, attack=0.002, decay=None, shape="sine", vib=0.0, clip=0.0):
    f = np.geomspace(f0, f1 or f0, n(dur)) * (1 + vib * np.sin(2 * np.pi * 5.2 * t(dur)))
    x = sine(f, dur) if shape == "sine" else saw(f, dur)
    if clip:
        x = np.tanh(x * clip)
    return norm(x) * env(dur, attack, decay or dur)


def impact(rng, weight=0.5, dur=None, bright=3000, wet=False):
    dur = dur or 0.18 + 0.3 * weight
    low = sine(np.geomspace(90 - 40 * weight, 32, n(dur)), dur) * env(dur, 0.001, dur * 0.9)
    body = norm(band(coloured(rng, dur, 1), 80, 700 - 300 * weight)) * env(dur, 0.001, dur * 0.5)
    snap = norm(band(white(rng, 0.03), bright)) * env(0.03, 0.0005, 0.012)
    x = mix([(0, low * (0.5 + 0.5 * weight)), (0, body * 0.8), (0, snap * 0.45)])
    if wet:
        x = mix([(0, x), (n(0.01), bubbles(rng, dur=0.2, rate=70, lo=300, hi=1400) * 0.5)])
    return np.tanh(x * 1.4)


def whoosh(rng, dur=0.3, low=300, high=1800, q=1.6):
    f = low * (high / low) ** np.sin(np.linspace(0, np.pi, n(dur)))
    return norm(swept(coloured(rng, dur, 0.6), f, q)) * swell(dur, 0.45, 0.5)


def crackle(rng, dur=0.6, rate=30, lo=1500, hi=7000, ms=3, fade=True):
    x = np.zeros(n(dur) + n(0.02))
    for _ in range(max(1, rng.poisson(rate * dur))):
        c = n(rng.uniform(0.5, 1.5) * ms / 1000)
        at = rng.integers(0, n(dur))
        x[at:at + c] += rng.standard_normal(c)[:len(x) - at] * np.exp(-np.arange(c) / c * 4)[:len(x) - at] * rng.random() ** 2
    x = norm(band(x, lo, hi))
    return x * np.linspace(1, 0, len(x)) ** 1.2 if fade else x


def fire(rng, dur=1.2, rate=18):
    roar = norm(band(coloured(rng, dur, 2), 60, 600)) * (0.8 + 0.2 * np.sin(2 * np.pi * 7 * t(dur)))
    c = crackle(rng, dur, rate, 1800, 8000, 3)[:n(dur)]
    whoomph = norm(swept(coloured(rng, dur, 1), np.geomspace(180, 900, n(dur)), 1)) * env(dur, 0.04, 0.5)
    return (roar * 0.6 + c * 0.5) * env(dur, 0.03, dur) + whoomph * 0.7


def drip(rng, f=700, room_s=0.0):
    f = f * rng.uniform(0.75, 1.3)
    d = 0.09
    x = sine(f * (1 + 1.2 * np.minimum(t(d) / 0.02, 1)), d) * env(d, 0.0008, 0.05)
    return room(rng, x, room_s, 0.6, 3000) if room_s else x


def bubbles(rng, dur=0.6, rate=30, lo=200, hi=900, fade=True):
    parts = []
    for _ in range(max(2, rng.poisson(rate * dur))):
        d = rng.uniform(0.02, 0.07)
        f = np.exp(rng.uniform(np.log(lo), np.log(hi)))
        parts.append((rng.integers(0, n(dur)), sine(f * np.linspace(1, rng.uniform(1.2, 2), n(d)), d) * env(d, 0.004, d) * rng.uniform(0.2, 1)))
    x = norm(mix(parts))
    return x * np.linspace(1, 0.1, len(x)) if fade else x


def splash(rng, dur=0.7, size=0.5):
    s = norm(band(white(rng, dur), 500 - 300 * size, 5000)) * env(dur, 0.012 + 0.04 * size, dur * 0.7)
    return mix([(0, s * 0.8), (n(0.03), bubbles(rng, dur * 0.7, 45, 220, 1300) * 0.6), (0, impact(rng, size, bright=1200) * 0.5 * size)])


def debris(rng, dur=0.5, count=12, lo=300, hi=2500):
    parts = [(0, np.zeros(n(dur)))]
    for _ in range(count):
        d = rng.uniform(0.01, 0.05)
        f = np.exp(rng.uniform(np.log(lo), np.log(hi)))
        parts.append((n(rng.random() ** 1.6 * dur), norm(peak(white(rng, d), f, 5)) * env(d, 0.0005, d * 0.6) * rng.uniform(0.2, 1)))
    return norm(mix(parts))


# ------------------------------------------------------------------ recipes: metal, glass, wood, paper
def bell(rng, f=440, dur=2.0, dull=0.0, strike=0.3):
    x = np.zeros(n(dur))
    for r, a, d in ((0.5, 0.35, 1.0), (1, 1, 1), (1.19, 0.3, 0.7), (2.76, 0.6, 0.53), (5.40, 0.35, 0.3), (8.93, 0.2, 0.17)):
        if r * f < 16000:
            x += np.sin(2 * np.pi * f * r * rng.uniform(0.999, 1.001) * t(dur) + rng.random()) * a * (1 - dull) ** (r / 3) * np.exp(-t(dur) * 6.9 / (d * dur))
    hit = norm(band(white(rng, 0.02), 2000, 8000)) * env(0.02, 0.0005, 0.01) * strike
    x[:len(hit)] += hit[:len(x)]
    fade = n(0.02)
    x[-fade:] *= np.linspace(1, 0, fade)
    return norm(x)


def glass(rng, dur=0.6, count=14, lo=2200, hi=7500):
    parts = [(0, norm(band(white(rng, 0.05), 2500)) * env(0.05, 0.0005, 0.03) * 0.8)]
    for _ in range(count):
        d = rng.uniform(0.05, 0.25)
        f = np.exp(rng.uniform(np.log(lo), np.log(hi)))
        parts.append((n(rng.random() ** 2 * dur), sine(f, d) * env(d, 0.0005, d * 0.8) * rng.uniform(0.1, 0.6)))
    return norm(mix(parts))


def coins(rng, count=6, dur=0.35):
    parts = []
    for _ in range(count):
        f, d = rng.uniform(3200, 5200), rng.uniform(0.08, 0.2)
        x = sum(sine(f * r, d) * a for r, a in ((1, 1), (1.47, 0.6), (2.09, 0.35))) * env(d, 0.0005, d)
        parts.append((n(rng.random() ** 1.3 * dur), x * rng.uniform(0.3, 1)))
    return norm(mix(parts))


def chain(rng, dur=0.7, rate=26):
    parts = [(0, np.zeros(n(dur)))]
    for _ in range(int(rate * dur)):
        f, d = rng.uniform(900, 3600), rng.uniform(0.02, 0.08)
        x = sum(sine(f * r, d) * a for r, a in ((1, 1), (1.62, 0.7), (2.41, 0.5))) * env(d, 0.0005, d * 0.6)
        parts.append((rng.integers(0, n(dur)), x * rng.random()))
    return norm(mix(parts))


def click(rng, f=3500, dur=0.02, body=0.4):
    x = norm(peak(white(rng, dur), f, 8)) * env(dur, 0.0004, dur * 0.5)
    return mix([(0, x), (0, sine(f * 0.45, dur) * env(dur, 0.0005, dur * 0.7) * body)])


def creak(rng, dur=0.8, f=220):
    """Stick and slip: pulses at a wandering rate through wood resonances."""
    rate = 28 * (1 + 0.8 * np.cumsum(rng.standard_normal(n(dur))) / np.sqrt(n(dur)))
    ph = np.cumsum(np.clip(rate, 8, 90)) / SR
    x = np.zeros(n(dur))
    x[1:] = np.diff(np.floor(ph)) * rng.uniform(0.5, 1, n(dur) - 1)
    y = sum(peak(x, f * r, 12) * a for r, a in ((1, 1), (2.3, 0.8), (4.1, 0.5), (6.7, 0.3)))
    return norm(y) * swell(dur, 0.2, 0.3)


def paper(rng, dur=0.35, rate=160, tear=False):
    x = crackle(rng, dur, rate, 1500, 9000, 2.5)[:n(dur)]
    if tear:
        x = x * 0.5 + norm(swept(white(rng, dur), np.geomspace(1800, 5200, n(dur)), 1.2)) * 0.6
    return norm(x) * swell(dur, 0.15, 0.5)


def cloth(rng, dur=0.3):
    return norm(band(coloured(rng, dur, 1), 250, 3500)) * swell(dur, 0.3, 0.6) * (0.7 + 0.3 * np.abs(np.sin(2 * np.pi * rng.uniform(6, 11) * t(dur))))


def step(rng, surface="stone"):
    heel, toe = rng.uniform(0.9, 1.1), n(rng.uniform(0.05, 0.08))
    if surface == "water":
        return norm(splash(rng, 0.32, 0.15))
    if surface == "wood":
        a = norm(peak(white(rng, 0.12), 170 * heel, 4)) * env(0.12, 0.001, 0.07)
        return norm(mix([(0, a), (toe, a * 0.4), (0, click(rng, 900, 0.02) * 0.25)]))
    if surface == "grass":
        return norm(mix([(0, crackle(rng, 0.16, 260, 1200, 7000, 2)), (0, impact(rng, 0.1, 0.09, 1000) * 0.5)]))
    if surface == "dirt":
        return norm(mix([(0, impact(rng, 0.15, 0.11, 900) * 0.9), (n(0.01), crackle(rng, 0.12, 180, 500, 3500, 3) * 0.45)]))
    a = norm(band(white(rng, 0.05), 700 * heel, 4200)) * env(0.05, 0.0006, 0.022)
    x = norm(mix([(0, a), (0, impact(rng, 0.05, 0.07, 1500) * 0.6), (toe, a * 0.45)]))
    return room(rng, x, 0.9, 0.35) if surface == "church" else x


# ------------------------------------------------------------------ recipes: guns
def gun(rng, kind="revolver"):
    crack_ms, hp, b0, b1, bd, tail = {"revolver": (30, 1500, 95, 45, 0.13, 0.7), "shotgun": (45, 800, 70, 32, 0.24, 1.2), "smg": (14, 1500, 110, 60, 0.06, 0.25), "far": (30, 900, 90, 45, 0.12, 1.0)}[kind]
    d = crack_ms / 1000 * 2
    crack = np.tanh(norm(band(white(rng, d), hp)) * env(d, 0.0004, crack_ms / 1000) * 3)
    body = sine(np.geomspace(b0 * rng.uniform(0.96, 1.04), b1, n(bd * 1.4)), bd * 1.4) * env(bd * 1.4, 0.001, bd)
    air = norm(band(coloured(rng, tail, 1), 60, 2200)) * env(tail, 0.004, tail * 0.8)
    x = mix([(0, crack * 0.9), (0, body), (0, air * 0.35)])
    if kind == "revolver":
        x = mix([(0, x), (n(0.09), click(rng, 3400) * 0.12)])
    return np.tanh(x * 1.3)


def reload(rng, kind="revolver"):
    if kind == "shotgun":
        return norm(mix([(0, click(rng, 1500, 0.05)), (n(0.18), click(rng, 2300, 0.05)), (n(0.24), impact(rng, 0.1, 0.08) * 0.6)]))
    parts = [(0, click(rng, 2100, 0.04))]
    for i in range(7):
        parts.append((n(0.1 + i * 0.045), click(rng, 3000 + 90 * i, 0.012) * 0.45))
    parts.append((n(0.5), click(rng, 1700, 0.05)))
    parts.append((n(0.505), impact(rng, 0.05, 0.05) * 0.5))
    return norm(mix(parts))


# ------------------------------------------------------------------ recipes: voices
def whisper(rng, dur=1.2, voices=1, reverse=False, shift=1.0):
    out = np.zeros(n(dur) + n(0.3))
    for _ in range(voices):
        at, sh = rng.uniform(0, 0.12), shift * rng.uniform(0.85, 1.15)
        while at < dur - 0.08:
            g = min(rng.uniform(0.08, 0.2), dur - at)
            v = formants(white(rng, g), rng.choice(list("aeiou")), sh, 8)
            s = band(white(rng, g), 4000) * 0.5
            x = norm(v) * env(g, 0.015, g) + norm(s) * env(g, 0.02, 0.06) * (rng.random() < 0.6) * 0.5
            i = n(at)
            out[i:i + len(x)] += x[:len(out) - i] * rng.uniform(0.5, 1)
            at += g + rng.uniform(0, 0.08) + (rng.uniform(0.15, 0.3) if rng.random() < 0.15 else 0)
    out = norm(out)
    return out[::-1].copy() if reverse else out


def creature(rng, f=90, dur=0.7, vowel="o", vowel2=None, bend=0.7, rough=0.5, wet=0.0, breath=0.3, shift=1.0, attack=0.05):
    """A throat that is not quite human: jittering pulses and breath through vowels, optionally full of water."""
    x = t(dur)
    jitter = np.interp(x, np.linspace(0, dur, max(4, int(dur * 40))), 1 + 0.12 * rough * rng.standard_normal(max(4, int(dur * 40))))
    f0 = f * rng.uniform(0.94, 1.06) * np.geomspace(1, bend, n(dur)) * jitter
    src = saw(f0, dur, rng) * (1 - 0.6 * rough * (sine(f0 / 2, dur) > 0)) + breath * norm(white(rng, dur))
    a = norm(formants(src, vowel, shift, 5))
    if vowel2:
        m = np.linspace(0, 1, n(dur))
        a = a * (1 - m) + norm(formants(src, vowel2, shift, 5)) * m
    if wet:
        lfo = np.interp(x, np.linspace(0, dur, max(4, int(dur * 26))), rng.uniform(0, 1, max(4, int(dur * 26))))
        b = np.zeros(n(dur) + n(0.1))
        w = bubbles(rng, dur, 40, 150, 700, False)[:len(b)]
        b[:len(w)] = w
        a = a * (1 - wet * lfo) + b[:n(dur)] * wet * 0.7
    return np.tanh(norm(a) * (1 + rough)) * env(dur, attack, dur * 1.1)


def squeak(rng, f=2600, dur=0.12, count=3):
    parts = []
    for i in range(count):
        d = dur * rng.uniform(0.6, 1.2)
        ff = f * rng.uniform(0.8, 1.3) * (1 + 0.5 * np.sin(np.linspace(0, np.pi, n(d))))
        parts.append((n(i * dur * rng.uniform(0.7, 1.3)), (sine(ff, d) + 0.4 * sine(ff * 2.02, d)) * swell(d, 0.2, 0.5) * rng.uniform(0.4, 1)))
    return norm(mix(parts))


def skitter(rng, dur=0.6, rate=34, f=2400):
    parts = [(0, np.zeros(n(dur)))]
    at = 0.0
    while at < dur:
        parts.append((n(at), click(rng, f * rng.uniform(0.7, 1.4), 0.012, 0.1) * rng.uniform(0.3, 1)))
        at += rng.exponential(1 / rate)
    return norm(mix(parts))


def choir(rng, notes=(146.8, 174.6, 220.0), dur=2.5, vowel="a", up=0.3, down=0.4, voices=3):
    x = np.zeros(n(dur))
    for f in notes:
        for _ in range(voices):
            vib = 1 + 0.006 * np.sin(2 * np.pi * rng.uniform(4.4, 5.6) * t(dur) + rng.random() * 6)
            x += saw(f * rng.uniform(0.994, 1.006) * vib, dur, rng)
    y = formants(x, vowel, 1, 6) + 0.05 * band(x, 100, 1200)
    return norm(band(y, 80, 4000)) * swell(dur, up, down)


# ------------------------------------------------------------------ recipes: the Hue, the mind, the sea
def hue(rng, dur=2.0, f=220, attack=0.004, decay=None, rise=1.0, sustain=False):
    """Three inharmonic FM bells that beat against each other. Always dry."""
    x = np.zeros(n(dur))
    tt = t(dur)
    jit = np.repeat(rng.standard_normal(int(dur * 23) + 2), SR // 23 + 1)[:n(dur)] * 0.003
    glide = np.geomspace(1, rise, n(dur))
    for base in (f, f * np.sqrt(2), f * np.pi / 2):
        fr = base * glide * (1 + jit)
        ph = 2 * np.pi * np.cumsum(fr) / SR
        index = 1.4 if sustain else 0.5 + 3.5 * np.exp(-tt * 2.2)
        x += np.sin(ph + index * np.sin(ph * np.sqrt(2)) + 0.3 * index * np.sin(ph * np.pi / 2))
    return norm(x) * (swell(dur, 0.25, 0.25) if sustain else env(dur, attack, decay or dur))


def heart(rng, second=0.18):
    def beat(f0, f1, g):
        d = 0.16
        return mix([(0, sine(np.geomspace(f0, f1, n(d)), d) * env(d, 0.003, 0.12)), (0, norm(band(coloured(rng, d, 2), 30, 150)) * env(d, 0.002, 0.05) * 0.4)]) * g
    return norm(mix([(0, beat(62, 42, 1)), (n(second), beat(52, 38, 0.6))]))


def foghorn(rng, dur=2.6, f=82):
    droop = np.interp(t(dur), [0, dur * 0.75, dur], [1, 1, 0.94])
    x = saw(f * droop, dur) + saw(f * 1.49 * droop, dur) * 0.7
    return norm(band(x, 50, 620)) * swell(dur, 0.12, 0.35)


def static(rng, dur=0.8):
    gate = np.repeat(rng.random(int(dur * 60) + 1) > 0.35, SR // 60 + 1)[:n(dur)]
    return norm(band(white(rng, dur), 1000, 3000) * (0.3 + 0.7 * gate) + 0.2 * sine(50, dur)) * swell(dur, 0.1, 0.1)


def sub(rng, f=45, dur=0.8, end=30):
    return sine(np.geomspace(f, end, n(dur)), dur) * env(dur, 0.02, dur)


# ------------------------------------------------------------------ loops (stereo, seamless)
class Loop:
    """A stereo buffer in which everything that reaches past the end comes back at the start."""

    def __init__(self, seconds):
        self.size = n(seconds)
        self.x = np.zeros((self.size, 2))

    def add(self, at, x, gain=1.0, pan=0.0):
        if x.ndim == 1:
            x = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)], 1) * 1.2
        i = int(at * SR) % self.size
        while len(x):
            take = min(len(x), self.size - i)
            self.x[i:i + take] += x[:take] * gain
            x, i = x[take:], 0
        return self

    def wet(self, rng, seconds, amount, hi=3500):
        for c in (0, 1):
            ir = band(white(rng, seconds) * np.exp(-t(seconds) * 6.9 / seconds), 150, hi)
            full = np.zeros(self.size)
            for i in range(0, len(ir), self.size):
                part = ir[i:i + self.size]
                full[:len(part)] += part
            y = np.fft.irfft(np.fft.rfft(self.x[:, c]) * np.fft.rfft(full), self.size)
            self.x[:, c] = self.x[:, c] + norm(y, np.abs(self.x[:, c]).max() + 1e-9) * amount
        return self


def endless(rng, seconds, power, lo, hi):
    """Stereo noise that loops: it is made in the frequency domain, so it is periodic by itself."""
    out = []
    count = n(seconds)
    k = np.fft.rfftfreq(count, 1 / SR)
    shape = np.maximum(k, 20) ** (-power / 2) / np.sqrt(1 + (lo / np.maximum(k, 1)) ** 4) / np.sqrt(1 + (k / hi) ** 4)
    for _ in (0, 1):
        x = np.fft.irfft(shape * (rng.standard_normal(len(k)) + 1j * rng.standard_normal(len(k))), count)
        out.append(x / x.std() * 0.2)
    return np.stack(out, 1)


def wander(rng, seconds, points, lo=0.0, hi=1.0):
    """A slow random curve that ends where it began."""
    p = rng.uniform(lo, hi, points)
    p = np.append(p, p[0])
    x = np.linspace(0, points, n(seconds), endpoint=False)
    i = x.astype(int)
    f = (1 - np.cos((x - i) * np.pi)) / 2
    return p[i] * (1 - f) + p[i + 1] * f


def bed(rng, dur=40, wind=0.0, surf=0.0, rain=0.0, drips=0.0, rumble=0.0, hum=0.0, insects=0.0, machine=0.0, drone=0.0, murmur=0.0, organ=0.0, lap=0.0, room_s=0.0):
    """What a place sounds like when nothing happens."""
    out = Loop(dur)
    if wind:
        for lo, hi in ((150, 500), (400, 1100)):
            g = wander(rng, dur, 9, 0.15, 1)[:, None]
            out.x += endless(rng, dur, 1, lo, hi) * g * wind
    if surf:
        at = 0.0
        while at < dur - 3:
            d = rng.uniform(5, 8)
            w = norm(band(coloured(rng, d, 1.4), 60, 900)) * swell(d, 0.35, 0.6)
            out.add(at, w, 0.35 * surf * rng.uniform(0.5, 1), rng.uniform(-0.5, 0.5))
            at += rng.uniform(4, 7)
    if lap:
        for _ in range(int(dur * 0.9)):
            d = rng.uniform(0.3, 0.7)
            out.add(rng.uniform(0, dur), norm(band(white(rng, d), 250, 700)) * swell(d, 0.3, 0.6), 0.1 * lap * rng.random(), rng.uniform(-0.9, 0.9))
        for _ in range(int(dur * 1.5)):
            out.add(rng.uniform(0, dur), bubbles(rng, 0.2, 20, 250, 800), 0.05 * lap * rng.random(), rng.uniform(-0.9, 0.9))
    if rain:
        out.x += endless(rng, dur, 0.4, 900, 7000) * 0.5 * rain * wander(rng, dur, 7, 0.75, 1)[:, None]
        for c in (0, 1):
            hits = np.zeros(out.size)
            i = rng.integers(0, out.size, int(900 * dur))
            hits[i] = rng.uniform(-1, 1, len(i)) ** 3
            out.x[:, c] += norm(band(hits, 2000, 6500)) * 0.25 * rain
    if drips:
        for _ in range(int(dur * 1.1 * drips) + 1):
            out.add(rng.uniform(0, dur), drip(rng, rng.uniform(500, 1200), 1.6), rng.uniform(0.05, 0.28), rng.uniform(-0.95, 0.95))
    if rumble:
        out.x += endless(rng, dur, 2, 24, 70) * 0.9 * rumble * wander(rng, dur, 6, 0.4, 1)[:, None]
    if hum:  # the farm: a tone that is almost too high to hear
        f = round(9800 * dur) / dur
        tone_ = np.sin(2 * np.pi * f * t(dur)) * wander(rng, dur, 8, 0.2, 1)
        out.x += np.stack([tone_, np.roll(tone_, 300)], 1) * 0.012 * hum
    if insects:
        for _ in range(int(dur * 0.5)):
            out.add(rng.uniform(0, dur), skitter(rng, 0.5, 60, 4200), 0.02 * insects, rng.uniform(-1, 1))
    if machine:
        beat = dur / round(dur / 1.6)
        for i in range(int(round(dur / beat))):
            out.add(i * beat, room(rng, impact(rng, 0.8, 0.4, 700), 1.4, 0.7, 1200), 0.10 * machine, -0.4)
            out.add(i * beat + beat * 0.45, room(rng, chain(rng, 0.25, 30), 1.2, 0.8, 1500), 0.035 * machine, -0.3)
    if drone or organ:
        for f, g in (((36.7, 0.5), (55, 0.35), (38.9, 0.25)) if not organ else ((73.4, 0.4), (110, 0.25), (146.8, 0.2), (207.6, 0.07))):
            f = round(f * dur) / dur
            x = saw(np.full(n(dur), f), dur)
            x = np.fft.irfft(np.fft.rfft(x) / (1 + (np.fft.rfftfreq(len(x), 1 / SR) / (260 if not organ else 900)) ** 2), len(x))
            g_ = g * (drone or organ) * wander(rng, dur, 5, 0.3, 1)
            out.x += np.stack([x * g_, np.roll(x, 700) * g_], 1) * 0.35
    if murmur:
        for _ in range(int(dur / 3)):
            d = rng.uniform(3, 6)
            out.add(rng.uniform(0, dur), choir(rng, (73.4, 77.8, 110), d, rng.choice(["o", "u"]), 0.4, 0.5, 2), 0.05 * murmur, rng.uniform(-0.8, 0.8))
    if room_s:
        out.wet(rng, room_s, 0.4, 2500)
    return out.x


def lamp(rng, dur=8):
    return endless(rng, dur, 0.5, 2500, 7000)[:, :1] * 0.35 + endless(rng, dur, 1, 100, 300)[:, :1] * 0.2


def flames(rng, dur=8):
    x = endless(rng, dur, 2, 60, 500)[:, 0] * 0.9
    for _ in range(int(dur * 12)):
        c = crackle(rng, 0.05, 60, 1800, 8000, 3)
        i = rng.integers(0, len(x) - len(c))
        x[i:i + len(c)] += c * rng.random() * 0.4
    return x


def water(rng, dur=8):
    x = Loop(dur)
    x.x += endless(rng, dur, 1, 300, 2500) * 0.4
    for _ in range(int(dur * 14)):
        x.add(rng.uniform(0, dur), bubbles(rng, 0.2, 25, 250, 1100), 0.18 * rng.random())
    return x.x[:, 0]


def whispers(rng, dur=20, voices=5):
    x = Loop(dur)
    for _ in range(voices):
        at = rng.uniform(0, 2)
        while at < dur:
            d = rng.uniform(1, 2.6)
            x.add(at, whisper(rng, d, 1, rng.random() < 0.5), rng.uniform(0.2, 0.5), rng.uniform(-1, 1))
            at += d + rng.uniform(0.3, 1.2)
    return x.x


def tinnitus(rng, dur=12):
    f = round(7200 * dur) / dur
    a = np.sin(2 * np.pi * f * t(dur)) * (0.8 + 0.2 * np.sin(2 * np.pi * round(0.3 * dur) / dur * t(dur)))
    return a * 0.5 + endless(rng, dur, 0, 6000, 12000)[:, 0] * 0.1


def dread(rng, dur=20):
    """Shepard glide: forever falling, never lower. One octave per loop; the end is blended into the start."""
    size, fade = n(dur), n(0.5)
    p = np.arange(size + fade) / size
    x = np.zeros((size + fade, 2))
    for base in (36.7, 38.9, 51.9):
        for o in range(9):
            octave = o + 1 - p
            g = np.exp(-((octave - 3) / 1.4) ** 2)
            ph = 2 * np.pi * np.cumsum(base * 2.0 ** (octave - 1)) / SR
            x[:, 0] += np.sin(ph) * g
            x[:, 1] += np.sin(ph + 0.7) * g
    w = np.linspace(0, 1, fade)[:, None]
    y = x[:size].copy()
    y[:fade] = y[:fade] * w + x[size:] * (1 - w)
    return y / 6


# ------------------------------------------------------------------ music
NOTE = {k: i for i, k in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def hz(name):
    return 440 * 2 ** ((NOTE[name[:-1]] + 12 * (int(name[-1]) + 1) - 69) / 12)


def pluck(rng, f, dur=2.5, bright=0.5):
    """Karplus-Strong as a filter; two strings slightly apart."""
    out = np.zeros(n(dur))
    for detune in (1, 1.0012):
        d = SR / (f * detune)
        burst = np.zeros(n(dur))
        burst[:int(d)] = band(rng.standard_normal(int(d)), None, 1500 + 5000 * bright)
        g = 0.996 ** (220 / max(f, 60))
        i = int(d - 0.5)
        frac = d - 0.5 - i
        a = np.zeros(i + 3)
        a[0] = 1
        a[i] = -g * 0.5 * (1 - frac)
        a[i + 1] = -g * 0.5
        a[i + 2] = -g * 0.5 * frac
        out += signal.lfilter([1], a, burst)
    return norm(out) * env(dur, 0.001, dur * 1.3)


def bow(rng, f, dur, up=0.25, down=0.3, hi=1400, harsh=0.0):
    x = sum(saw(f * d * (1 + 0.004 * np.sin(2 * np.pi * rng.uniform(4.5, 5.5) * t(dur))), dur, rng) for d in (0.997, 1, 1.004))
    if harsh:
        x = x + harsh * norm(band(white(rng, dur), 1800, 5000)) * 2
    return norm(band(x, 60, hi)) * swell(dur, up, down)


def pipe(rng, f, dur, up=0.05, down=0.1):
    x = sum(np.sin(2 * np.pi * f * r * t(dur) + rng.random() * 6) * a for r, a in ((0.5, 0.4), (1, 1), (2, 0.6), (3, 0.3), (4, 0.25), (6, 0.12)) if f * r < 9000)
    return norm(x + 0.04 * norm(band(white(rng, dur), 1000, 4000))) * swell(dur, up, down)


def drum(rng, f=70, dur=0.6, skin=0.3):
    return norm(mix([(0, sine(np.geomspace(f * 1.7, f, n(dur)), dur) * env(dur, 0.001, dur * 0.8)), (0, norm(band(white(rng, 0.08), 200, 2500)) * env(0.08, 0.001, 0.05) * skin)]))


def music(rng, part="drone", bpm=96, bars=8, root="D", mood=0):
    """One stem. Stems with the same bpm and bars start together and stay together."""
    beat = 60 / bpm
    out = Loop(bars * 4 * beat)
    total = bars * 4 * beat
    low = hz(root + "2")
    # The mode of the game: root, lowered second, minor third, raised fourth, fifth, lowered sixth.
    scale = [1, 2 ** (1 / 12), 2 ** (3 / 12), 2 ** (6 / 12), 2 ** (7 / 12), 2 ** (8 / 12)]
    if part == "drone":
        for k, r in enumerate((0.5, 1, scale[4], scale[(1, 3, 5, 2, 1, 3, 5)[mood % 7]] * 2)):
            for b in range(0, bars, 2):
                d = 2 * 4 * beat * 1.35
                out.add(b * 4 * beat + k * 0.3, bow(rng, low * r, d, 0.4, 0.4, 500 + 60 * (mood % 4)), 0.16 / (1 + 0.6 * k) * rng.uniform(0.6, 1), (-0.5, 0, 0.5, -0.2)[k])
        out.wet(rng, 2.5, 0.35, 1800)
    elif part == "piano":
        for b in range(bars):
            if rng.random() < 0.72:
                for _ in range(rng.integers(1, 4)):
                    at = (b * 4 + rng.choice([0, 1, 1.5, 2, 3, 3.5])) * beat
                    out.add(at, pluck(rng, low * 2 * scale[rng.integers(0, 6)] * rng.choice([1, 2]), 3.5, 0.3), rng.uniform(0.12, 0.3), rng.uniform(-0.4, 0.4))
        out.wet(rng, 3, 0.5)
    elif part == "hub":  # warmer: a slow waltz of the same notes, with a bass under it
        chords = ((1, scale[2], scale[4]), (scale[5] / 2, 1, scale[2]), (2 ** (5 / 12), scale[5], 2), (scale[4] / 2, 2 ** (11 / 12) / 1, scale[4]))
        for b in range(bars):
            c = chords[b // 2 % 4]
            out.add(b * 4 * beat, bow(rng, low * c[0] / (2 if c[0] > 1.3 else 1), 4 * beat * 1.2, 0.2, 0.4, 420), 0.2)
            for i, r in enumerate((c[0], c[1], c[2], c[1])):
                if rng.random() < 0.85:
                    out.add((b * 4 + i) * beat, pluck(rng, low * 2 * r, 3, 0.25), 0.16, -0.25 + 0.15 * i)
            if b % 2 == 1:
                out.add((b * 4 + 2.5) * beat, pluck(rng, low * 4 * c[rng.integers(0, 3)], 3.5, 0.4), 0.16, 0.35)
        out.wet(rng, 2, 0.4)
    elif part == "haven":
        for b in range(0, bars, 2):
            for r in ((1, 2 ** (4 / 12), 2 ** (7 / 12), 2) if b % 4 == 0 else (2 ** (5 / 12) / 1, 2 ** (9 / 12), 2, 2 ** (4 / 12))):
                out.add(b * 4 * beat, pipe(rng, low * 2 * r, 8 * beat * 1.15, 0.25, 0.3), 0.07, rng.uniform(-0.3, 0.3))
        out.wet(rng, 2, 0.4, 2500)
    elif part == "drums":
        for b in range(bars):
            for q, g in ((0, 1), (0.75, 0.45), (1.5, 0.6), (2.5, 0.8), (3.25, 0.4)) + (((3.5, 0.5), (3.75, 0.6)) if b % 4 == 3 else ()):
                out.add((b * 4 + q) * beat, drum(rng, 58 if g > 0.5 else 82, 0.6), 0.5 * g, rng.uniform(-0.2, 0.2))
            for q in range(4):
                out.add((b * 4 + q + 0.5) * beat, click(rng, 1900, 0.03, 0.2), 0.06, 0.5)
        out.wet(rng, 1.2, 0.2, 2000)
    elif part == "bones":  # a dance on dry wood: the great skeleton of the museum
        tune = (0, 2, 4, 2, 5, 4, 2, None, 0, 2, 3, 2, 4, 3, 1, None) if mood % 2 == 0 else (4, None, 2, None, 5, 4, 3, 2)
        for b in range(bars):
            for i in range(8):
                s = tune[(b * 8 + i) % len(tune)]
                if s is None:
                    continue
                f = low * 4 * scale[s] * (2 if b % 4 == 3 and i % 2 else 1)
                x = mix([(0, sine(f, 0.16) * env(0.16, 0.001, 0.07)), (0, 0.5 * sine(f * 3.93, 0.09) * env(0.09, 0.001, 0.03)), (0, 0.35 * click(rng, 2600, 0.03, 0.3))])
                out.add((b * 4 + i * 0.5 + rng.uniform(-0.01, 0.01)) * beat, norm(x), 0.3 * (1 if i % 4 == 0 else 0.7), 0.3 * (-1) ** i)
            out.add((b * 4 + 3.75) * beat, skitter(rng, 0.25, 40, 1700), 0.12, -0.5)
        out.wet(rng, 1.6, 0.3)
    elif part == "strings":
        pattern = (0, 0, 1, 0, 0, 3, 2, 1) if mood % 2 == 0 else (0, 2, 0, 1, 0, 3, 0, 4)
        for b in range(bars):
            for i, s in enumerate(pattern):
                up = 2 if b % 4 == 3 and i > 4 else 1
                out.add((b * 4 + i * 0.5) * beat, bow(rng, low * scale[s] * up, 0.45 * beat, 0.05, 0.5, 1700, 0.15), 0.2 * (1 if i % 4 == 0 else 0.7), -0.35)
        out.wet(rng, 1.2, 0.25)
    elif part == "stabs":
        for b in range(0, bars, 2):
            for q, d in ((0, 1.5), (5.5, 2)):
                for r in (1, scale[1], scale[3], 2):
                    x = bow(rng, low * r, d * beat, 0.04, 0.6, 1100) if mood % 2 == 0 else pipe(rng, low * 2 * r, d * beat, 0.02, 0.3)
                    out.add((b * 4 + q) * beat, np.tanh(x * 1.6), 0.13, rng.uniform(-0.5, 0.5))
        out.wet(rng, 1.8, 0.35)
    elif part == "organ":  # the Sermon
        for b in range(0, bars, 2):
            for r in ((0.5, 1, scale[2], scale[4]), (0.5, scale[1], scale[3], scale[5]), (0.5, 1, scale[3], scale[4]), (scale[1] / 2, scale[1], scale[2], scale[5]))[b // 2 % 4]:
                out.add(b * 4 * beat, pipe(rng, low * 2 * r, 8 * beat * 1.02, 0.02, 0.06), 0.12, rng.uniform(-0.4, 0.4))
        out.wet(rng, 3.5, 0.5, 3000)
    elif part == "choir":
        for b in range(0, bars, 2):
            notes = [low * 2 * r for r in ((1, scale[2], scale[4]), (scale[1], scale[3], scale[5]))[b // 2 % 2]]
            out.add(b * 4 * beat, choir(rng, notes, 8 * beat * 1.15, "a" if b % 4 == 0 else "o", 0.2, 0.3, 2), 0.3)
        out.wet(rng, 3, 0.5)
    elif part == "hue":
        for b in range(0, bars, 2):
            out.add(b * 4 * beat, hue(rng, 8 * beat * 1.1, (220, 233, 208, 247)[b // 2 % 4], sustain=True), 0.25, rng.uniform(-0.3, 0.3))
    elif part == "menu":
        for b in range(0, bars, 2):
            for r in (0.5, 1, scale[4]):
                out.add(b * 4 * beat, bow(rng, low * r, 8 * beat * 1.3, 0.35, 0.4, 600), 0.12)
        for b, q, s in ((0, 0, 4), (0, 2, 5), (1, 1, 3), (2, 0, 2), (3, 0, 1), (3, 2, 0), (4, 0, 4), (4, 2, 5), (5, 1, 2), (6, 0, 3), (7, 0, 0)):
            if b < bars:
                out.add((b * 4 + q) * beat, pluck(rng, low * 4 * scale[s], 4, 0.35), 0.24, -0.1)
        for i in range(3):
            d = 7
            out.add(i * total / 3, norm(band(coloured(rng, d, 1.4), 60, 800)) * swell(d, 0.4, 0.5), 0.08, rng.uniform(-0.6, 0.6))
        out.wet(rng, 3, 0.5)
    else:
        raise ValueError("unknown part " + part)
    return out.x


RECIPES = {f.__name__: f for f in (noise, tone, impact, whoosh, crackle, fire, drip, bubbles, splash, debris, bell, glass, coins, chain, click, creak, paper, cloth, step, gun, reload, whisper, creature, squeak, skitter, choir, hue, heart, foghorn, static, sub, bed, lamp, flames, water, whispers, tinnitus, dread, pluck, bow, pipe, drum, music)}
SPECIAL = ("r", "db", "at", "reverse", "room", "times", "every")


# ------------------------------------------------------------------ rendering
def render(event, variant):
    seed = int(hashlib.sha256((event["id"] + "/" + str(variant)).encode()).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed)
    parts = []
    for layer in event["layers"]:
        args = {k: v for k, v in layer.items() if k not in SPECIAL}
        times = layer.get("times", 1)
        for i in range(times):
            x = RECIPES[layer["r"]](rng, **args)
            if layer.get("reverse"):
                x = x[::-1].copy()
            if layer.get("room"):
                x = room(rng, x, layer["room"])
            at = n(layer.get("at", 0) + i * layer.get("every", 0.1) * rng.uniform(0.9, 1.1)) if layer.get("at") or i else 0
            parts.append((at, x * 10 ** (layer.get("db", 0) / 20)))
    if len(parts) == 1:
        x = parts[0][1]
    else:
        x = mix(parts)
    if event.get("loop"):
        # Beds and stems keep their own loudness relative to each other; only clipping is prevented.
        m = np.abs(x).max()
        return x * min(1, 0.89 / m) if event["group"] in ("music", "ambience") else norm(x, 0.89)
    end = min(len(x), n(0.008))
    x[-end:] *= np.linspace(1, 0, end)
    return norm(x, 0.89)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--only", default="")
    p.add_argument("--force", action="store_true")
    p.add_argument("--ffmpeg", default=shutil.which("ffmpeg"))
    p.add_argument("--data", default=os.path.join(ROOT, "Assets", "Data", "sounds.json"))
    a = p.parse_args()
    if not a.ffmpeg:
        sys.exit("ffmpeg not found")
    events = json.load(open(a.data, encoding="utf-8"))["events"]
    cache_path = os.path.join(ROOT, "Logs", "synth_cache.json")
    cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
    made, wanted = 0, set()
    for e in events:
        folder = os.path.join(OUT, e["group"])
        os.makedirs(folder, exist_ok=True)
        key = hashlib.sha256(json.dumps([VERSION, e["layers"], e.get("loop", False), [inspect.getsource(RECIPES[l["r"]]) for l in e["layers"]]], sort_keys=True).encode()).hexdigest()
        for v in range(1, e.get("variants", 1) + 1):
            name = "%s_%02d.ogg" % (e["id"], v)
            path = os.path.join(folder, name)
            wanted.add(os.path.normpath(path))
            if not e["id"].startswith(a.only) or (not a.force and cache.get(name) == key and os.path.exists(path)):
                continue
            x = render(e, v)
            channels = 1 if x.ndim == 1 else x.shape[1]
            raw = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
            subprocess.run([a.ffmpeg, "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", str(channels), "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
                            "-c:a", "libvorbis", "-q:a", "3" if e["group"] in ("music", "ambience") else "4", path], input=raw, check=True)
            cache[name] = key
            if made % 50 == 0:
                json.dump(cache, open(cache_path, "w"))
            made += 1
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
    json.dump(cache, open(cache_path, "w"))
    stray = [os.path.join(d, f) for d, _, fs in os.walk(OUT) for f in fs if f.endswith(".ogg") and os.sep + "VO" not in d and os.path.normpath(os.path.join(d, f)) not in wanted]
    print("%d events, %d clips made, %d clips in total" % (len(events), made, len(wanted)))
    for s in stray:
        print("not in sounds.json: " + os.path.relpath(s, ROOT))


if __name__ == "__main__":
    main()
