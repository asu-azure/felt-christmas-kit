"""Colour grade: softer highlights, a little glow, vignette and film grain."""
import numpy as np
from PIL import Image, ImageFilter

LUMA = np.array([.3, .59, .11], np.float32)


def grade(im, seed=0, lift=.55, grain=.014):
    """lift: 0 keeps the shadows deep, 1 opens them up."""
    im = im.convert("RGB")
    w, h = im.size
    a = np.asarray(im, np.float32) / 255
    if lift:
        lum = (a @ LUMA)[..., None]
        up = 1 - (1 - np.power(lum, 1 - .20 * lift)) ** (1 + .22 * lift)
        a = np.clip(a * np.minimum(up / np.maximum(lum, .004), 2.2), 0, 1)
    small = np.asarray(Image.fromarray((a * 255).astype("uint8")).resize((w // 4, h // 4), Image.BOX), np.float32) / 255
    bright = small * np.clip((small.max(2, keepdims=True) - .62) / .38, 0, 1)
    halo = Image.fromarray((bright * 255).astype("uint8"))
    blur = lambda r: np.asarray(halo.filter(ImageFilter.GaussianBlur(r * w / 1280)).resize((w, h), Image.BICUBIC), np.float32) / 255
    a = 1 - (1 - a) * (1 - .22 * blur(3)) * (1 - .34 * blur(18) * np.array([1.15, .85, .65], np.float32))
    lum = (a @ LUMA)[..., None]
    a = lum + (a - lum) * .92
    shadows, lights = np.clip(1 - lum * 2.2, 0, 1), np.clip((lum - .45) * 1.8, 0, 1)
    a += shadows * np.array([-.012, .006, .022], np.float32) + lights * np.array([.030, .008, -.030], np.float32)
    a = np.clip(a, 0, 1)
    a = a * a * (3 - 2 * a) * .35 + a * .65
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]
    a *= (1 - .30 * np.clip(x * x * .75 + y * y * .55 - .25, 0, 1))[..., None].astype(np.float32)
    a += np.random.default_rng(seed).normal(0, grain, (h, w, 1)).astype(np.float32) * (1 - .5 * lum)
    return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8"))
