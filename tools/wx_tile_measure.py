"""Measure the real-world tile size of the wx_* textures from their own pixels: find the dominant vertical period (brick course / roof gauge /
slab length) by autocorrelation of the high-passed row profile, then tile_m = width_px * gauge_m / period_px.  Writes Assets/Art/tile_metres.txt.
  python tools/wx_tile_measure.py"""
import os, re, sys
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
TEX = os.path.join(ROOT, 'Assets', 'Art', 'Textures')

# (regex on texture id) -> physical size in metres of ONE period along the measured axis
GAUGE = [
    (r'^wx_brick_', 0.075),                 # UK brick course: 65 mm brick + 10 mm mortar
    (r'^wx_roof_(interlock|conc)', 0.34),   # concrete interlocking tile gauge
    (r'^wx_roof_clay', 0.30),
    (r'^wx_roof_(slate|dark)', 0.22),
    (r'^wx_slab_', 0.60),                   # 600 mm paving flags
    (r'^wx_block_', 0.10), (r'^wx_herringbone_', 0.10),
    (r'^wx_stone_cladding', 0.12),
    (r'^wx_fence_', 0.14), (r'^wx_wood_', 0.14), (r'^wx_door_', 0.14),
]
FIXED = {   # no strong periodic structure: sensible real-world sizes (metres across the texture)
    'wx_tarmac_': 1.6, 'wx_road_': 3.0, 'wx_concrete_': 1.2, 'wx_render_': 2.4, 'wx_roughcast_': 1.6, 'wx_pebbledash_': 1.6, 'wx_grass_': 2.4,
    'wx_gravel_': 1.0, 'wx_leaf_': 1.2, 'wx_soil_': 1.0, 'wx_moss_': 0.9, 'wx_mud_': 1.2, 'wx_metal_': 0.8,
}


def period(img):
    g = np.asarray(img.convert('L'), np.float32)
    H, W = g.shape
    row = g.mean(axis=1)
    row = row - np.convolve(row, np.ones(min(41, H // 4 | 1)) / min(41, H // 4 | 1), mode='same')   # high-pass
    row = row * np.hanning(H)
    ac = np.correlate(row, row, mode='full')[H - 1:]
    ac = ac / (ac[0] + 1e-9)
    lo, hi = 6, H // 2
    seg = ac[lo:hi]
    k = int(np.argmax(seg)) + lo
    # refine to the fundamental: prefer the smallest lag whose peak is >= 70% of the max
    peaks = [i for i in range(lo + 1, hi - 1) if ac[i] > ac[i - 1] and ac[i] >= ac[i + 1] and ac[i] >= 0.7 * ac[k]]
    return (peaks[0] if peaks else k), float(ac[k])


lines = []
for name in sorted(os.listdir(TEX)):
    if not name.startswith('wx_'):
        continue
    f = os.path.join(TEX, name, name + '_diff.png')
    if not os.path.exists(f):
        continue
    img = Image.open(f)
    W, H = img.size
    gauge = next((g for rx, g in GAUGE if re.match(rx, name)), None)
    if gauge:
        p, conf = period(img.resize((min(W, 1024), int(H * min(W, 1024) / W))))
        scale = W / min(W, 1024)
        p *= scale
        m = W * gauge / p
        note = 'period %.0fpx conf %.2f' % (p, conf)
        if conf < 0.12:
            m = FIXED.get(next((k for k in FIXED if name.startswith(k)), ''), 2.0)
            note += ' (weak -> default)'
    else:
        m = next((v for k, v in FIXED.items() if name.startswith(k)), 2.0)
        note = 'default'
    m = float(np.clip(m, 0.4, 12.0))
    lines.append('%s=%.3f' % (name, m))
    print('%-34s %5dx%-5d tile %6.2f m   %s' % (name, W, H, m, note))
open(os.path.join(ROOT, 'Assets', 'Art', 'tile_metres.txt'), 'w').write('\n'.join(lines) + '\n')
print(len(lines), 'written')
