"""Music and sound effects made with numpy, so there is nothing to license.

The tune is the chorus of Jingle Bells (1857, public domain). Times below follow the
shots in film.py: if you move something there, move its sound here.
"""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

SR = 44100
rng = np.random.default_rng(7)
clock = lambda d: np.arange(int(d * SR)) / SR
hz = lambda midi: 440 * 2 ** ((midi - 69) / 12)


def band(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], "band", fs=SR, output="sos"), x)


def soft(x, attack=.002, release=.03):
    n, a, r = len(x), max(1, int(attack * SR)), max(1, int(release * SR))
    e = np.ones(n)
    e[:a] = np.linspace(0, 1, a)
    e[-r:] *= np.linspace(1, 0, r)
    return x * e


def music_box(m, d=1.4):
    t, f = clock(d), hz(m)
    return soft(np.sin(2 * np.pi * f * t) * np.exp(-t * 4) + .35 * np.sin(2 * np.pi * 3.0 * f * t) * np.exp(-t * 9) + .12 * np.sin(2 * np.pi * 6.1 * f * t) * np.exp(-t * 22))


def pluck(m, d=.8):
    t, f = clock(d), hz(m)
    return soft(sum(np.sin(2 * np.pi * k * f * t) / k ** 1.3 * np.exp(-t * (4 + 2.5 * k)) for k in range(1, 9)) * .8)


def strings(m, d):
    t = clock(d)
    x = sum(((hz(m) * q * t) % 1) * 2 - 1 for q in (.996, 1, 1.0045)) / 3
    return soft(sosfilt(butter(2, min(5000, hz(m) * 5), "low", fs=SR, output="sos"), x), .25, .4)


def sleigh():
    t = clock(.16)
    return soft(band(rng.normal(0, 1, len(t)), 5200, 12000) * np.exp(-t * 34) + .3 * np.sin(2 * np.pi * 6800 * t) * np.exp(-t * 40))


def whoosh(d, lo, hi):
    n = int(d * SR)
    x, y, parts = rng.normal(0, 1, n), np.zeros(n), 20
    for k in range(parts):
        c = lo * (hi / lo) ** ((k + .5) / parts)
        y += band(x, c * .7, c * 1.4) * np.maximum(0, 1 - np.abs(np.arange(n) / (n / parts) - k - .5))
    return y * np.sin(np.pi * np.linspace(0, 1, n)) ** 2


def pop(f=430):
    t = clock(.13)
    return soft(np.sin(2 * np.pi * np.cumsum(f * (1 + 2.5 * t / .13)) / SR) * np.exp(-t * 28))


def thud():
    t = clock(.14)
    return soft(np.sin(2 * np.pi * 120 * t * np.exp(-t * 4)) * np.exp(-t * 32))


def write(path, film):
    total = int(film.DURATION * SR)
    music, effects = np.zeros((total + SR * 4, 2)), np.zeros((total + SR * 4, 2))

    def add(track, at, x, gain, pan=0.0):
        i = int(at * SR)
        x = x[:len(track) - i]
        angle = (pan + 1) * np.pi / 4
        track[i:i + len(x), 0] += x * gain * np.cos(angle)
        track[i:i + len(x), 1] += x * gain * np.sin(angle)

    E, G, C, D = 76, 79, 72, 74
    # wide shot: the tune, slowly, on a music box
    beat = .30
    for i, m in ((0, E), (1, E), (2, E), (4, E), (5, E), (6, E), (8, E), (9, G), (10, C), (11, D)):
        add(music, i * beat + .05, music_box(m), .30, .1)
    for i, m in ((0, 48), (2, 55), (4, 48), (6, 55), (8, 48), (10, 55)):
        add(music, i * beat + .05, pluck(m), .26, -.2)
    # gift shot: waiting, pop, and a rising sparkle with the star
    add(music, 3.65, music_box(E, 2.0), .30, .1)
    for i, m in enumerate((48, 55, 60, 55, 50, 57)):
        add(music, 3.65 + i * .30, pluck(m), .22, -.2)
    add(effects, 3.95, whoosh(.5, 400, 1500), .16, -.2)
    add(effects, 5.36, pop(), .42)
    add(effects, 5.40, whoosh(.35, 500, 2400), .20, .2)
    for i, m in enumerate((67, 71, 74, 79, 83, 86, 91)):
        add(music, 5.55 + i * .20, music_box(m, 1.8), .15, -.3 + .1 * i)
    for m in (55, 59, 62, 65):
        add(music, 5.5, strings(m, 2.2), .055)
    # star shot: flight, landing, lights, then the tune again, faster and with sleigh bells
    add(effects, 7.45, whoosh(1.35, 350, 2800), .34, -.3)
    add(effects, 8.76, thud(), .30, -.4)
    for i, m in enumerate((96, 91, 88, 84, 79, 76)):
        add(music, 8.76 + i * .16, music_box(m, 1.6), .13, -.6 + .1 * i)
    start, beat = 8.80, .20
    for i, m in ((0, E), (1, E), (2, E), (4, E), (5, E), (6, E), (8, E), (9, G), (10, C), (11.5, D), (12, E)):
        add(music, start + i * beat, music_box(m), .34, .1)
        add(music, start + i * beat, pluck(m - 12), .18, -.1)
    for i in range(0, 12, 2):
        add(music, start + i * beat, pluck(48 if i % 4 == 0 else 55), .30, -.2)
        for m in (60, 64, 67):
            add(music, start + (i + 1) * beat, pluck(m, .4), .08, .25)
    for i in range(24):
        if start + i * beat / 2 < film.DURATION - .3:
            add(music, start + i * beat / 2, sleigh(), .10 if i % 2 == 0 else .05, .35)
    for m in (48, 60, 64, 67, 72):
        add(music, start + 12 * beat, strings(m, 1.0), .06)
    for at in (8.85 + .42, 8.95 + .42, 9.31 + .42, 9.41 + .42):
        add(effects, at, thud(), .16)

    n = int(1.4 * SR)
    room = rng.normal(0, 1, (n, 2)) * np.exp(-np.arange(n) / SR * 4.6)[:, None]
    room /= np.sqrt((room ** 2).sum(0))
    wet = np.stack([fftconvolve(music[:, c], room[:, c])[:len(music)] for c in (0, 1)], 1)
    x = np.tanh((music + .24 * wet + effects)[:total] * 1.2)
    fade = int(.6 * SR)
    x[-fade:] *= np.linspace(1, 0, fade)[:, None]
    wavfile.write(path, SR, (x / np.abs(x).max() * .89 * 32767).astype(np.int16))
    return path
