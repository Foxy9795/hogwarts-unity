"""Post-process Harry's exported skin texture: the MakeHuman face island has brown, stippled 'scalp' regions that
land on the jaw/neck and read as stubble. Hair covers the real scalp, so recolour those regions to skin tone.
Run after tools/blender/harry.py:  python tools/fix_harry_skin.py"""
import os
import numpy as np
from PIL import Image, ImageFilter

p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Assets', 'Resources', 'Characters', 'Harry.fbm', 'young_lightskinned_female_diffuse.png')
im = Image.open(p).convert('RGB')
a = np.asarray(im, dtype=np.float32)
x0, y0, x1, y1 = 1250, 300, 2048, 1800                      # head island
reg = a[y0:y1, x0:x1].copy()
sat = reg[..., 0] - reg[..., 2]
mask = np.clip((sat - 58.0) / 26.0, 0.0, 1.0)
mask[sat > 105.0] = 0.0                                          # lips and other strong reds stay untouched
yy, xx = np.mgrid[0:reg.shape[0], 0:reg.shape[1]]
for cx, cy, r in ((610, 760, 95), (480, 450, 70), (480, 1040, 70), (460, 640, 55), (460, 840, 55)):   # lips, ears, eyes (head-island coordinates)
    mask[(xx - cx) ** 2 + (yy - cy) ** 2 < r * r] = 0.0
mask = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), dtype=np.float32) / 255.0
skin = np.array([228.0, 198.0, 178.0], dtype=np.float32)
lum = reg.mean(axis=2, keepdims=True)
target = skin * (0.75 + 0.25 * lum / max(1.0, lum.mean()))     # keep a little of the original grain
reg = reg * (1 - mask[..., None]) + target * mask[..., None]
a[y0:y1, x0:x1] = reg
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(p)
print('fixed', p, 'changed share', round(float(mask.mean()), 3))


# ---- eyes: Harry has green eyes. Recolour only the (brown/red) iris pixels, keep the white of the eye.
ep = os.path.join(os.path.dirname(p), 'brown_eye.png')
if os.path.exists(ep):
    eim = Image.open(ep).convert('RGBA')
    e = np.asarray(eim, dtype=np.float32)
    r, g, b = e[..., 0], e[..., 1], e[..., 2]
    iris = np.clip(((r - b) - 35.0) / 25.0, 0.0, 1.0) * (r > g * 1.15)
    iris = np.asarray(Image.fromarray((iris * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32) / 255.0
    green = np.stack([0.30 * r + 0.45 * g, 1.05 * r + 0.15 * g, 0.55 * b + 0.15 * g], axis=-1)
    e[..., :3] = e[..., :3] * (1 - iris[..., None]) + np.clip(green, 0, 255) * iris[..., None]
    Image.fromarray(np.clip(e, 0, 255).astype(np.uint8), 'RGBA').save(ep)
    print('eyes recoloured', round(float(iris.mean()), 3))


# ---- eye sockets: the MakeHuman face texture paints eyes + brown lids; our 3D eyeballs replace them, so soften the lids to skin
sim = Image.open(p).convert('RGB')
a2 = np.asarray(sim, dtype=np.float32)
yy, xx = np.mgrid[0:a2.shape[0], 0:a2.shape[1]]
for ex, ey in ((1250 + 465, 300 + 680), (1250 + 465, 300 + 830)):
    r2 = ((xx - ex) ** 2 + (yy - ey) ** 2) / (86.0 ** 2)
    m = np.clip(1.4 - r2, 0.0, 1.0)[..., None]
    skin_c = np.array([224.0, 190.0, 168.0], dtype=np.float32)
    a2 = a2 * (1 - m * 0.92) + skin_c * m * 0.92
sim = Image.fromarray(np.clip(a2, 0, 255).astype(np.uint8))
# ---- the lightning-bolt scar on Harry's forehead (head-island coordinates; the forehead is toward -x in this rotated island)
from PIL import ImageDraw
layer = Image.new('L', sim.size, 0)
d = ImageDraw.Draw(layer)
cx, cy = 1250 + 365, 300 + 700
pts = [(cx - 56, cy - 14), (cx - 22, cy + 10), (cx - 30, cy + 14), (cx + 4, cy + 2), (cx - 4, cy - 1), (cx + 44, cy - 18)]
d.line(pts, fill=255, width=9, joint='curve')
layer = layer.filter(ImageFilter.GaussianBlur(1.4))
a2 = np.asarray(sim, dtype=np.float32)
m2 = (np.asarray(layer, dtype=np.float32) / 255.0)[..., None]
scar = np.array([150.0, 52.0, 56.0], dtype=np.float32)
a2 = a2 * (1 - 0.95 * m2) + scar * 0.95 * m2
Image.fromarray(np.clip(a2, 0, 255).astype(np.uint8)).save(p)
print('scar painted')
