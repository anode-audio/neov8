"""Adds the light of lit.png to panel.png, the way the plugin will: as an additive layer.

usage: glow.py <folder> <pixels per mm>      needs numpy, pillow"""
import sys
import numpy as np
from PIL import Image, ImageFilter

out, k = sys.argv[1], float(sys.argv[2])
panel = Image.open(f"{out}/panel.png").convert("RGB")
lit = Image.open(f"{out}/lit.png").convert("L").resize(panel.size, Image.LANCZOS)
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 0, None) ** (1 / 2.4) - .055)
blur = lambda mm: np.asarray(lit.filter(ImageFilter.GaussianBlur(mm * k)), float)[..., None] / 255
light = (blur(.06) * [.95, .016, .010] + blur(.35) * [.30, .008, .005] + blur(1.6) * [.13, .002, .002] + blur(5) * [.04, .0005, .0005])
a = lin(np.asarray(panel, float) / 255) + light
Image.fromarray((np.clip(srgb(a), 0, 1) * 255 + .5).astype("uint8")).save(f"{out}/proof.png")
