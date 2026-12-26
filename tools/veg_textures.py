"""Foliage textures for the veg_ hedge / ground-cover modules, built from CC0 photographic sources that were downloaded into Incoming/veg/:
  Poly Haven   periwinkle_plant (photo-scanned glossy leaves -> privet sprigs), nettle_plant, dandelion_01, celandine_01, weed_plant_02,
               grass_medium_02, moss_01   (CC0)
  ambientCG    ScatteredLeaves004-007 (leaf litter cut-outs), Ground023 (damp leafy soil), Moss002 (moss carpet)   (CC0)
  OpenGameArt  vegetation_hedge_22 (seamless photo of a clipped hedge), vegetation_hedge_43, ivy_leaf_01_a (ivy leaf)   (CC0)
Writes (all new folders, nothing existing is touched):
  Assets/Art/Textures/leaf_hedge2/leaf_hedge2_diff.png         2048 RGBA sprig atlas (see tools/blender/veg_atlas.py for the layout)
  Assets/Art/Textures/leaf_hedge2_wall{,b,c}/..._diff.png      2048 RGB hedge surface, 2.3 m square, woody base painted at the bottom
  Assets/Art/Textures/leaf_ground2/leaf_ground2_diff.png       2048 RGBA ground-cover atlas
  Assets/Art/Textures/leaf_veg_soil/..., leaf_veg_moss/...     1024 RGB tiles
Run:  python -I tools/veg_textures.py [hedge|wall|ground|soil|all]   (python -I: the inputs are untrusted downloads)
"""
import importlib.util
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
INC = os.path.join(ROOT, 'Incoming', 'veg')
TEX = os.path.join(ROOT, 'Assets', 'Art', 'Textures')
SCRATCH = os.environ.get('VEG_SCRATCH', os.path.join(INC, 'work'))

_spec = importlib.util.spec_from_file_location('veg_atlas', os.path.join(HERE, 'blender', 'veg_atlas.py'))
atlas_cfg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(atlas_cfg)


# ------------------------------------------------------------------------------------------------------------------ colour helpers
def rgb2hsv(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = mx - mn
    h = np.zeros_like(mx)
    nz = d > 1e-6
    rc = np.where(nz, (mx - r) / np.where(nz, d, 1), 0)
    gc = np.where(nz, (mx - g) / np.where(nz, d, 1), 0)
    bc = np.where(nz, (mx - b) / np.where(nz, d, 1), 0)
    h = np.where(mx == r, bc - gc, np.where(mx == g, 2.0 + rc - bc, 4.0 + gc - rc))
    h = (h / 6.0) % 1.0
    h = np.where(nz, h, 0.0)
    s = np.where(mx > 1e-6, d / np.where(mx > 1e-6, mx, 1), 0.0)
    return np.stack([h * 360.0, s, mx], -1)


def hsv2rgb(hsv):
    h = (hsv[..., 0] % 360.0) / 60.0
    s, v = hsv[..., 1], hsv[..., 2]
    i = np.floor(h).astype(int) % 6
    f = h - np.floor(h)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    out = np.zeros(hsv.shape, np.float32)
    for k, (a, b, c) in enumerate(((v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q))):
        m = i == k
        out[..., 0] = np.where(m, a, out[..., 0])
        out[..., 1] = np.where(m, b, out[..., 1])
        out[..., 2] = np.where(m, c, out[..., 2])
    return out


def retarget(rgb, alpha, target_hsv, jitter=(0, 0, 0), rs=None, keep=0.0):
    """Move the mean colour of a leaf (alpha-weighted) to target_hsv = (hue deg, sat, val); detail (veins, spots, highlights) is kept.
    keep=0..1 keeps part of the original colour so yellow/green photo variation survives."""
    hsv = rgb2hsv(rgb)
    w = np.clip(alpha, 0, 1)
    ws = w.sum() + 1e-6
    mh = math.atan2((np.sin(np.radians(hsv[..., 0])) * w).sum(), (np.cos(np.radians(hsv[..., 0])) * w).sum())
    mh = math.degrees(mh) % 360.0
    ms = (hsv[..., 1] * w).sum() / ws
    mv = (hsv[..., 2] * w).sum() / ws
    th, ts, tv = target_hsv
    if rs is not None:
        th += rs.uniform(-jitter[0], jitter[0])
        ts *= 1 + rs.uniform(-jitter[1], jitter[1])
        tv *= 1 + rs.uniform(-jitter[2], jitter[2])
    dh = ((th - mh + 180.0) % 360.0) - 180.0
    out = hsv.copy()
    out[..., 0] = hsv[..., 0] + dh * (1 - keep)
    out[..., 1] = np.clip(hsv[..., 1] * (ts / max(ms, 1e-3)) ** (1 - keep), 0, 1)
    out[..., 2] = np.clip(hsv[..., 2] * (tv / max(mv, 1e-3)) ** (1 - keep), 0, 1)
    return hsv2rgb(out)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def pnoise(w, h, rs, octaves=5, base=2, comps=5):
    """Periodic (tileable in x and y) fBm in roughly 0..1 via random Fourier components."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xx *= 2 * math.pi / w
    yy *= 2 * math.pi / h
    acc = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        f = base * (2 ** o)
        for _ in range(comps):
            fx, fy = rs.randint(-f, f + 1), rs.randint(0, f + 1)
            if fx == 0 and fy == 0:
                fx = 1
            acc += amp * np.cos(xx * fx + yy * fy + rs.uniform(0, 2 * math.pi)).astype(np.float32)
        tot += amp * math.sqrt(comps / 2.0)
        amp *= 0.55
    return np.clip(0.5 + 0.5 * acc / tot * 1.6, 0, 1)


def dilate_fill(rgb, valid):
    """Fill pixels where valid is False with the nearest valid pixel colour (no dark fringes after alpha cut / mip filtering)."""
    if valid.all() or not valid.any():
        return rgb
    idx = ndi.distance_transform_edt(~valid, return_distances=False, return_indices=True)
    return rgb[idx[0], idx[1]]


def to_img(rgb, alpha=None):
    a = np.clip(rgb, 0, 1)
    if alpha is None:
        return Image.fromarray((a * 255 + 0.5).astype(np.uint8), 'RGB')
    return Image.fromarray((np.dstack([a, np.clip(alpha, 0, 1)[..., None]]) * 255 + 0.5).astype(np.uint8), 'RGBA')


def from_img(im):
    arr = np.asarray(im.convert('RGBA'), np.float32) / 255.0
    return arr[..., :3], arr[..., 3]


def save_tex(name, im, suffix='diff', fmt='PNG'):
    d = os.path.join(TEX, name)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f'{name}_{suffix}.png')
    im.save(p, optimize=False)
    print('wrote', p, im.size, os.path.getsize(p) // 1024, 'KB')


# ------------------------------------------------------------------------------------------------------------------ island extraction
class Leaf:
    """A cut-out plant part, oriented with its base at the left-middle and its tip pointing +x."""
    def __init__(self, rgb, alpha, name=''):
        self.rgb, self.alpha, self.name = rgb.astype(np.float32), alpha.astype(np.float32), name
        self.h, self.w = alpha.shape


def islands(rgb_path, alpha_path, min_area=1500, closing=2, alpha_thr=0.5, rgb_override=None):
    """Connected components of an opacity map -> list of (rgb crop, alpha crop, bbox) with colours padded into the transparent texels."""
    rgb = np.asarray(Image.open(rgb_override or rgb_path).convert('RGB'), np.float32) / 255.0
    a = np.asarray(Image.open(alpha_path).convert('L'), np.float32) / 255.0
    m = a > alpha_thr
    lab, n = ndi.label(ndi.binary_closing(m, iterations=closing))
    out = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        area = int((lab[sl] == i).sum())
        if area < min_area:
            continue
        pad = 8
        y0, y1 = max(0, sl[0].start - pad), min(a.shape[0], sl[0].stop + pad)
        x0, x1 = max(0, sl[1].start - pad), min(a.shape[1], sl[1].stop + pad)
        own = ndi.binary_dilation(lab[y0:y1, x0:x1] == i, iterations=pad)
        al = a[y0:y1, x0:x1] * own
        out.append((rgb[y0:y1, x0:x1].copy(), al, (x0, y0, x1, y1), area))
    return out


def clean_edge(rgb, alpha, erode=2, soft=0.8):
    """Remove the dark outline photogrammetry cut-outs leave, soften the edge, and pad colours outward."""
    solid = alpha > 0.5
    core = ndi.binary_erosion(solid, iterations=erode + 1) if erode >= 0 else solid
    rgb = dilate_fill(rgb, core)
    cut = ndi.binary_erosion(solid, iterations=erode) if erode > 0 else solid
    al = ndi.gaussian_filter(cut.astype(np.float32), soft)
    al = np.clip((al - 0.2) / 0.6, 0, 1)
    return rgb, al


def orient(rgb, alpha, tip_taper_test=True):
    """Rotate so the long axis is horizontal, base (narrow end) at the left."""
    ys, xs = np.nonzero(alpha > 0.5)
    pts = np.stack([xs, ys], 1).astype(np.float64)
    c = pts.mean(0)
    cov = np.cov((pts - c).T)
    ev, evec = np.linalg.eigh(cov)
    ax = evec[:, 1]
    ang = math.degrees(math.atan2(ax[1], ax[0]))
    im = to_img(rgb, alpha)
    # PIL rotates counter-clockwise; image y points down
    big = max(im.size) * 2
    canvas = Image.new('RGBA', (big, big), (0, 0, 0, 0))
    canvas.paste(im, ((big - im.size[0]) // 2, (big - im.size[1]) // 2))
    canvas = canvas.rotate(ang, resample=Image.BICUBIC, center=(big / 2 + (c[0] - im.size[0] / 2), big / 2 + (c[1] - im.size[1] / 2)))
    r, a = from_img(canvas)
    ys, xs = np.nonzero(a > 0.05)
    r, a = r[ys.min():ys.max() + 1, xs.min():xs.max() + 1], a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    prof = (a > 0.5).sum(0).astype(np.float32)
    n = max(4, int(len(prof) * 0.16))
    if prof[:n].mean() > prof[-n:].mean():
        r, a = r[:, ::-1], a[:, ::-1]
    return np.ascontiguousarray(r), np.ascontiguousarray(a)


def leaf_from_island(rgb, al, name='', erode=2):
    rgb, al = clean_edge(rgb, al, erode=erode)
    r, a = orient(rgb, al)
    return Leaf(r, a, name)


# ------------------------------------------------------------------------------------------------------------------ leaf / sprig painter
def leaf_image(leaf, length_px, width_mul, tip_sharp, target_hsv, rs, jitter=(5, 0.12, 0.12), keep=0.0, gloss=0.0, flip=False, bend=0.0):
    """Scaled, narrowed, tip-sharpened, recoloured copy of a leaf as an RGBA PIL image (base at left-middle)."""
    rgb, a = leaf.rgb, leaf.alpha
    if flip:
        rgb, a = rgb[::-1], a[::-1]
    h, w = a.shape
    if tip_sharp > 0 or width_mul != 1.0 or bend != 0:
        xs = np.linspace(0, 1, w, dtype=np.float32)
        g = (1.0 - tip_sharp * smoothstep(0.50, 1.0, xs) ** 1.3) * width_mul
        yy = (np.arange(h, dtype=np.float32) - h / 2.0)[:, None]
        src_y = h / 2.0 + yy / g[None, :] + (bend * h * (xs[None, :] ** 2))
        src_x = np.broadcast_to(np.arange(w, dtype=np.float32)[None, :], (h, w))
        coords = np.stack([src_y, src_x])
        ra = np.stack([ndi.map_coordinates(rgb[..., k], coords, order=1, mode='constant', cval=0.0) for k in range(3)], -1)
        rgb_n = dilate_fill(ra, ndi.map_coordinates(a, coords, order=1, mode='constant', cval=0.0) > 0.6)
        a_n = ndi.map_coordinates(a, coords, order=1, mode='constant', cval=0.0)
        rgb, a = rgb_n, a_n
    rgb = retarget(rgb, a, target_hsv, jitter, rs, keep)
    if gloss > 0:                                                    # soft sky reflection on one half of the blade: glossy privet
        h2, w2 = a.shape
        yy, xx = np.mgrid[0:h2, 0:w2].astype(np.float32)
        cy = h2 * rs.uniform(0.28, 0.42)
        blob = np.exp(-(((xx - w2 * rs.uniform(0.45, 0.65)) / (w2 * 0.28)) ** 2 + ((yy - cy) / (h2 * 0.16)) ** 2))
        rgb = rgb + (np.array([0.72, 0.80, 0.78], np.float32) - rgb) * (gloss * blob[..., None])
    im = to_img(rgb, a)
    sc = length_px / float(w)
    nw, nh = max(2, int(round(w * sc))), max(2, int(round(h * sc)))
    return im.resize((nw, nh), Image.LANCZOS)


class Canvas:
    """RGB + alpha float canvas with painter's-algorithm leaf placement and AO-style drop shadows onto what is already there."""
    def __init__(self, size):
        self.n = size
        self.rgb = np.zeros((size, size, 3), np.float32)
        self.a = np.zeros((size, size), np.float32)

    def paste(self, im, base, angle_deg, shadow=0.45, shadow_off=(10, 14), shadow_blur=9, pivot=None):
        """Paste RGBA PIL image with its pivot (default left-middle) at base=(x,y); angle: direction of the leaf axis, degrees, 0 = +x (right), 90 = up."""
        w, h = im.size
        pv = pivot or (0, h / 2.0)
        R = int(max(w, h) * 1.05) + 4
        layer = Image.new('RGBA', (2 * R, 2 * R), (0, 0, 0, 0))
        layer.paste(im, (int(R - pv[0]), int(R - pv[1])))
        layer = layer.rotate(angle_deg, resample=Image.BICUBIC, center=(R, R))
        lr, la = from_img(layer)
        x0, y0 = int(round(base[0])) - R, int(round(base[1])) - R
        sx0, sy0 = max(0, -x0), max(0, -y0)
        ex, ey = min(2 * R, self.n - x0), min(2 * R, self.n - y0)
        if ex <= sx0 or ey <= sy0:
            return
        dx0, dy0 = x0 + sx0, y0 + sy0
        lr, la = lr[sy0:ey, sx0:ex], la[sy0:ey, sx0:ex]
        dh, dw = la.shape
        if shadow > 0:
            sh = ndi.shift(la, (shadow_off[1], shadow_off[0]), order=1)
            sh = ndi.gaussian_filter(sh, shadow_blur)
            region = (slice(dy0, dy0 + dh), slice(dx0, dx0 + dw))
            k = 1.0 - shadow * np.clip(sh * 1.4, 0, 1) * (1 - la)
            self.rgb[region] *= k[..., None]
        region = (slice(dy0, dy0 + dh), slice(dx0, dx0 + dw))
        ca = self.a[region]
        oa = la + ca * (1 - la)
        denom = np.maximum(oa, 1e-5)[..., None]
        self.rgb[region] = (lr * la[..., None] + self.rgb[region] * (ca * (1 - la))[..., None]) / denom
        self.a[region] = oa

    def stroke(self, pts, radii, color, taper_color=None):
        """Tapered stem drawn as stamped discs along a polyline (pts: (N,2)), colour is (r,g,b) 0..1 or a function t->rgb."""
        img = Image.new('RGBA', (self.n, self.n), (0, 0, 0, 0))
        dr = ImageDraw.Draw(img)
        n = len(pts)
        for i, ((x, y), r) in enumerate(zip(pts, radii)):
            t = i / max(1, n - 1)
            col = color(t) if callable(color) else color
            c = tuple(int(255 * max(0, min(1, v))) for v in col) + (255,)
            dr.ellipse([x - r, y - r, x + r, y + r], fill=c)
        img = img.filter(ImageFilter.GaussianBlur(0.8))
        r, a = from_img(img)
        oa = a + self.a * (1 - a)
        denom = np.maximum(oa, 1e-5)[..., None]
        self.rgb = (r * a[..., None] + self.rgb * (self.a * (1 - a))[..., None]) / denom
        self.a = oa

    def downsample(self, size):
        im = to_img(self.rgb, self.a).resize((size, size), Image.LANCZOS)
        r, a = from_img(im)
        r = dilate_fill(r, a > 0.4)
        return r, a


# ------------------------------------------------------------------------------------------------------------------ source loaders
def load_periwinkle():
    base = os.path.join(INC, 'ph_periwinkle_plant', 'textures')
    d = os.path.join(base, 'periwinkle_plant_%s_2k.%s')
    isl = islands(d % ('diff', 'jpg'), d % ('opacity', 'png'), min_area=9000)
    green, yellow, twig = [], [], []
    for rgb, al, bb, area in isl:
        sol = al > 0.5
        mc = rgb[sol].mean(0)
        w, h = bb[2] - bb[0], bb[3] - bb[1]
        if w > 1000 or h > 1000:
            if max(w, h) > 1000 and min(w, h) > 600:
                twig.append((rgb, al))
            continue
        if mc[0] > 0.5 and mc[2] < 0.3 and mc[1] > 0.45:
            yellow.append(leaf_from_island(rgb, al, 'peri_y'))
        elif mc[0] > 0.6 and mc[2] > 0.45:
            continue                                                     # flower
        elif 0.1 < mc[1] < 0.6 and mc[0] < 0.45 and min(w, h) > 80 and max(w, h) < 700 and area > 20000:
            green.append(leaf_from_island(rgb, al, 'peri_g'))
    return green, yellow, twig


# ------------------------------------------------------------------------------------------------------------------ privet sprig atlas
# target mean colours (hue deg, sat, val) of the leaf upper surface under overcast November light
PRIVET = dict(
    green=(98, 0.50, 0.30), light=(88, 0.52, 0.42), dark=(106, 0.46, 0.17), yellowish=(68, 0.58, 0.48),
    yellow=(54, 0.68, 0.62), brown=(32, 0.62, 0.30), newgrowth=(80, 0.56, 0.50), deadbrown=(26, 0.55, 0.22))


def twig_colour(old):
    return (0.33, 0.29, 0.17) if not old else (0.28, 0.22, 0.15)


def bezier(p0, p1, p2, n):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2


def _pick_leaf(rs, kind, t, greens, yellows):
    """Choose (target colour, source pool, gloss) for one leaf of a sprig of the given kind; t = 0 at the shoot base .. 1 at the tip."""
    r = rs.random()
    pool_y = yellows if yellows else greens
    if kind == 'dark':
        return PRIVET['dark'], greens, 0.0
    if kind == 'newgrowth':
        return (PRIVET['newgrowth'] if t < 0.75 else (86, 0.50, 0.62)), greens, 0.05
    if kind == 'dead':
        if r < 0.55:
            return PRIVET['deadbrown'], pool_y, 0.0
        if r < 0.8:
            return PRIVET['brown'], pool_y, 0.0
        return PRIVET['yellowish'], pool_y, 0.0
    if kind == 'autumn':
        if r < 0.36:
            return PRIVET['yellowish'], pool_y, 0.0
        if r < 0.50:
            return PRIVET['yellow'], pool_y, 0.0
        if r < 0.56:
            return PRIVET['brown'], pool_y, 0.0
    elif kind == 'yellowish':
        if r < 0.18:
            return PRIVET['yellowish'], pool_y, 0.0
        if r < 0.25:
            return PRIVET['yellow'], pool_y, 0.0
    elif r < 0.04:
        return PRIVET['yellowish'], pool_y, 0.0
    return (PRIVET['light'] if rs.random() < 0.28 else PRIVET['green']), greens, rs.uniform(0.0, 0.24)


def _shoot(cv, rs, base, heading, length, n_nodes, kind, base_len, depth, specs, bend=0.12, thick=1.0):
    """Grow one twig (stroked into cv) and append its leaf specs to `specs`; recursion adds a few side shoots."""
    S = cv.n
    hd = math.radians(heading)
    tip = base + np.array([math.cos(hd), -math.sin(hd)]) * length
    nrm = np.array([-math.sin(hd), -math.cos(hd)])
    ctrl = (base + tip) / 2 + nrm * length * rs.uniform(-bend, bend)
    path = bezier(base, ctrl, tip, 140)
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    cum /= cum[-1]
    radii = (7.5 * (1 - 0.65 * cum) + 1.8) * thick
    old = kind in ('dead', 'bare')
    nz = np.array([rs.uniform(-0.03, 0.03) for _ in range(len(path))])
    cv.stroke(path, radii, lambda t, o=old, nz=nz: tuple(c * (1.0 + nz[min(len(nz) - 1, int(t * len(nz)))]) for c in twig_colour(o and t < 0.6)))
    ts = np.cumsum([0.93 ** k for k in range(n_nodes + 1)])
    ts = (ts - ts[0]) / (ts[-1] - ts[0])
    ts = (0.12 if depth == 0 else 0.10) + ts * 0.88
    sub_nodes = set(rs.sample(range(1, max(2, n_nodes - 1)), k=min(2 if kind != 'bare' else 0, max(0, n_nodes - 2)))) if depth == 0 and n_nodes > 3 else set()
    drift = rs.choice((0, 1))
    for k, t in enumerate(ts[1:] if kind == 'bare' else ts):
        i = int(min(len(path) - 2, t * (len(path) - 1)))
        pos = path[i]
        d = path[i + 1] - path[i]
        d /= (np.linalg.norm(d) + 1e-9)
        dir_ang = math.degrees(math.atan2(-d[1], d[0]))
        shrink = (1.0 - 0.58 * t ** 1.3) * (1.1 if kind == 'newgrowth' else 1.0) * (0.86 if depth else 1.0)
        wide = ((k + drift) % 2 == 0)
        for side in (-1, 1):
            spread = (rs.uniform(46, 72) if wide else rs.uniform(16, 32)) * side + rs.uniform(-7, 7)
            ln = base_len * shrink * (1.0 if wide else rs.uniform(0.66, 0.82)) * rs.uniform(0.86, 1.1)
            specs.append((0 if wide else 1, depth, k, side, pos.copy(), dir_ang + spread, ln, t))
        if k in sub_nodes:
            sd = rs.choice((-1, 1))
            _shoot(cv, rs, pos.copy(), dir_ang + sd * rs.uniform(32, 52), length * rs.uniform(0.34, 0.5), rs.randint(3, 4), kind, base_len, 1, specs, bend=0.2, thick=0.7)
    if kind != 'bare':
        for side in (-1, 1):
            specs.append((2, depth, 99, side, path[-1].copy(), math.degrees(math.atan2(-(path[-1][1] - path[-5][1]), path[-1][0] - path[-5][0])) + side * 22, base_len * 0.30, 1.0))


def make_sprig(rs, greens, yellows, kind, S=1024):
    """One privet shoot with side shoots: opposite pairs of photo leaves along a thin twig, base at bottom centre, axis up."""
    cv = Canvas(S)
    nodes = {'green': (7, 9), 'yellowish': (7, 9), 'autumn': (7, 9), 'dead': (5, 7), 'newgrowth': (7, 9), 'dark': (7, 9), 'bare': (3, 4)}[kind]
    n_nodes = rs.randint(*nodes)
    length = S * rs.uniform(0.66, 0.80) * (0.8 if kind == 'bare' else 1.0)
    base = np.array([S * rs.uniform(0.47, 0.53), S * 0.985])
    heading = 90 + rs.uniform(-9, 9)
    base_len = S * rs.uniform(0.185, 0.225)
    specs = []
    _shoot(cv, rs, base, heading, length, n_nodes, kind, base_len, 0, specs)
    # painter's order: side shoots + wide pairs first (underneath), foreshortened pairs and buds over them; low nodes over high ones
    specs.sort(key=lambda o: (-o[1], o[0] if o[0] != 2 else 3, -o[2]))
    for kcls, depth, k, side, pos, ang, ln, t in specs:
        if kind == 'bare' and rs.random() < 0.35:
            continue
        if kcls == 2:
            tgt, src, gl = PRIVET['newgrowth'], greens, 0.0
        else:
            tgt, src, gl = _pick_leaf(rs, kind, t, greens, yellows)
        leaf = src[rs.randrange(len(src))]
        im = leaf_image(leaf, ln, rs.uniform(0.78, 0.93), rs.uniform(0.38, 0.55), tgt, rs, jitter=(6, 0.10, 0.16), keep=0.0,
                        gloss=gl, flip=rs.random() < 0.5, bend=rs.uniform(-0.06, 0.06))
        cv.paste(im, pos, ang, shadow=0.5)
    return cv


def make_ivy_sprig(rs, S=1024):
    """Ivy runner: dark leaves with pale veins on a thin stem (ivy_leaf_01_a.png), base bottom centre."""
    src = Image.open(os.path.join(INC, 'oga_ivy_leaf_01', 'ivy_leaf_01_a.png')).convert('RGBA')
    rgb, a = from_img(src)
    rgb, a = clean_edge(rgb, a, erode=1)
    # source leaf: blade up, stalk down -> rotate to base-left,tip-right
    r = np.rot90(rgb, -1)
    aa = np.rot90(a, -1)
    ys, xs = np.nonzero(aa > 0.05)
    base_leaf = Leaf(np.ascontiguousarray(r[ys.min():ys.max() + 1, xs.min():xs.max() + 1]), np.ascontiguousarray(aa[ys.min():ys.max() + 1, xs.min():xs.max() + 1]), 'ivy')
    cv = Canvas(S)
    base = np.array([S * 0.5, S * 0.985])
    tip = base + np.array([rs.uniform(-0.2, 0.2) * S, -S * rs.uniform(0.78, 0.9)])
    ctrl = (base + tip) / 2 + np.array([rs.uniform(-0.2, 0.2) * S, 0])
    path = bezier(base, ctrl, tip, 160)
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    cum /= cum[-1]
    cv.stroke(path, 5.0 * (1 - 0.5 * cum) + 2, (0.20, 0.17, 0.11))
    n = 7
    side = 1
    leaves = []
    for k in range(n):
        t = 0.12 + 0.86 * k / (n - 1)
        i = int(min(len(path) - 2, t * (len(path) - 1)))
        pos = path[i]
        d = path[i + 1] - path[i]
        d /= (np.linalg.norm(d) + 1e-9)
        dir_ang = math.degrees(math.atan2(-d[1], d[0]))
        ln = S * rs.uniform(0.27, 0.33) * (1 - 0.45 * t)
        leaves.append((k, pos.copy(), dir_ang + side * rs.uniform(52, 82), ln, t))
        side = -side
    for k, pos, ang, ln, t in sorted(leaves, key=lambda x: -x[0]):
        tgt = (rs.uniform(112, 128), rs.uniform(0.38, 0.5), rs.uniform(0.15, 0.24)) if rs.random() < 0.85 else (92, 0.5, 0.26)
        im = leaf_image(base_leaf, ln, rs.uniform(0.92, 1.1), 0.0, tgt, rs, jitter=(4, 0.08, 0.1), keep=0.25, flip=rs.random() < 0.5)
        cv.paste(im, pos, ang, shadow=0.5)
    return cv


def build_hedge_atlas(seed=3):
    rs = random.Random(seed)
    greens, yellows, twigs = load_periwinkle()
    print('periwinkle leaves: green', len(greens), 'yellow', len(yellows), 'twigs', len(twigs))
    cells = [None] * 16
    plan = []
    for kind, idxs in atlas_cfg.HEDGE_CELLS.items():
        for i in idxs:
            plan.append((i, kind))
    final = Image.new('RGBA', (2048, 2048), (0, 0, 0, 0))
    mean_cols = {}
    for i, kind in sorted(plan):
        if kind == 'ivy':
            cv = make_ivy_sprig(rs)
        else:
            cv = make_sprig(rs, greens, yellows, kind)
        rgb, a = cv.downsample(512)
        # margin: keep 6 px of empty border so mip chains of neighbouring cells never leak into a sprig
        a[:6, :] = 0
        a[-2:, :] = 0
        a[:, :6] = 0
        a[:, -6:] = 0
        im = to_img(rgb, a)
        c, r_ = i % 4, i // 4
        final.paste(im, (c * 512, r_ * 512))
        sol = a > 0.5
        mean_cols[i] = (kind, tuple(int(x * 255) for x in rgb[sol].mean(0)) if sol.any() else None, int(sol.sum()))
    for i, v in mean_cols.items():
        print('cell', i, v)
    save_tex(atlas_cfg.HEDGE_ATLAS, final)
    return final


# ------------------------------------------------------------------------------------------------------------------ hedge wall textures
def build_wall(name, target_hsv, seed, roll_seed, yellow_amt=0.10, dead_amt=0.05, base_dark=1.0, N=2048):
    """Opaque 2.3 m x 2.3 m clipped-hedge surface: photographic leaf mass (OpenGameArt vegetation_hedge_22, CC0) re-graded to dark
    November privet, patchy yellowing, and a leggy woody base (stems, dead leaves, soil) painted into the bottom ~0.5 m (image bottom = ground)."""
    rs = np.random.RandomState(seed)
    prs = random.Random(seed)
    T = np.asarray(Image.open(os.path.join(INC, 'oga_hedge_22', 'vegetation_hedge_22.png')).convert('RGB'), np.float32) / 255.0
    rr = np.random.RandomState(roll_seed)
    variants = []
    for k in range(4):
        t = T[:, ::-1] if k in (1, 3) else T
        t = t[::-1] if k in (2, 3) else t
        t = np.roll(np.roll(t, int(rr.randint(0, 1024)), 0), int(rr.randint(0, 1024)), 1)
        variants.append(np.tile(t, (2, 2, 1)))
    n1, n2 = pnoise(N, N, rs, 3, 2), pnoise(N, N, rs, 3, 2)
    sel = (n1 > 0.5).astype(np.int32) + 2 * (n2 > 0.5).astype(np.int32)
    P = np.zeros((N, N, 3), np.float32)
    for k in range(4):
        w = ndi.gaussian_filter((sel == k).astype(np.float32), 4.0)
        P += variants[k] * w[..., None]
    P = np.clip(P / np.maximum(1e-3, sum(ndi.gaussian_filter((sel == k).astype(np.float32), 4.0) for k in range(4)))[..., None], 0, 1)
    # grade to the dark olive of November privet and add large-scale colour variation
    P = retarget(P, np.ones((N, N), np.float32), target_hsv, keep=0.0)
    hsv = rgb2hsv(P)
    low = pnoise(N, N, rs, 4, 2)
    hsv[..., 2] *= np.exp((low - 0.5) * 0.55)
    hsv[..., 0] += (pnoise(N, N, rs, 3, 3) - 0.5) * 22
    yel = smoothstep(0.66 - yellow_amt, 0.82, pnoise(N, N, rs, 5, 4))
    hsv[..., 0] = hsv[..., 0] * (1 - 0.55 * yel) + 62 * 0.55 * yel
    hsv[..., 1] = hsv[..., 1] * (1 - 0.05 * yel)
    hsv[..., 2] = hsv[..., 2] * (1 + 0.28 * yel)
    dead = smoothstep(0.80 - dead_amt, 0.90, pnoise(N, N, rs, 6, 5))
    hsv[..., 0] = hsv[..., 0] * (1 - dead) + 34 * dead
    hsv[..., 2] = hsv[..., 2] * (1 - 0.35 * dead)
    P = hsv2rgb(np.clip(hsv, [-1000, 0, 0], [1000, 1, 1]))
    zz = (N - 1 - np.arange(N, dtype=np.float32)) / N * atlas_cfg.WALL_METRES            # height of every row in metres
    Z = zz[:, None] * np.ones((1, N), np.float32)
    # woody base layer
    cv = Canvas(N)
    bg = np.zeros((N, N, 3), np.float32)
    nb = pnoise(N, N, rs, 6, 6)
    bg[:] = np.array([0.075, 0.062, 0.045], np.float32) * (0.55 + 0.9 * nb[..., None]) * base_dark
    cv.rgb = bg.copy()
    cv.a = np.ones((N, N), np.float32)
    ppm = N / atlas_cfg.WALL_METRES
    nst = 46
    for i in range(nst):
        u0 = (i + prs.uniform(-0.35, 0.35)) / nst * N
        z_top = prs.uniform(0.55, 1.1)
        lean = prs.uniform(-0.35, 0.35)
        wob = prs.uniform(0.02, 0.06)
        th = prs.uniform(12, 24)
        pts, rad = [], []
        for j in range(60):
            t = j / 59.0
            zt = t * z_top
            x = u0 + (lean * zt + wob * math.sin(t * 7 + i)) * ppm
            y = N - 1 - zt * ppm
            pts.append((x, y))
            rad.append(th * (1 - 0.55 * t) * 0.5 + 2)
        col0 = np.array([0.30, 0.235, 0.17]) * prs.uniform(0.7, 1.1) * base_dark
        for off in (-N, 0, N):
            cv.stroke([(x + off, y) for x, y in pts], rad, lambda t, c=col0: tuple(c * (1.0 - 0.45 * t) * (1 + 0.0)))
        # side twigs
        for _ in range(prs.randint(2, 5)):
            j = prs.randint(6, 40)
            x, y = pts[j]
            ang = prs.uniform(-1.2, 1.2) + (-math.pi / 2)
            ln = prs.uniform(0.06, 0.2) * ppm
            tw = [(x + math.cos(ang) * ln * q + 0, y + math.sin(ang) * ln * q) for q in np.linspace(0, 1, 14)]
            for off in (-N, 0, N):
                cv.stroke([(a_ + off, b_) for a_, b_ in tw], [max(1.5, th * 0.22 * (1 - q * 0.7)) for q in np.linspace(0, 1, 14)], tuple(col0 * 0.9))
    yel_leaves = [l for l in _WALL_LEAVES['yellow']] or _WALL_LEAVES['green']
    for _ in range(95):                                                                      # dead leaves caught in the stems
        z = abs(prs.gauss(0.0, 0.2)) + 0.025
        lf = prs.choice(yel_leaves + _WALL_LEAVES['green'][:2])
        tgt = prs.choice((PRIVET['brown'], PRIVET['deadbrown'], PRIVET['yellowish'], (30, 0.5, 0.20), (36, 0.55, 0.34)))
        im = leaf_image(lf, prs.uniform(0.045, 0.085) * ppm, prs.uniform(0.8, 1.0), 0.4, tgt, prs, flip=prs.random() < 0.5)
        cv.paste(im, (prs.uniform(0, N), N - 1 - z * ppm), prs.uniform(0, 360), shadow=0.55)
    for _ in range(36):                                                                      # a few surviving green leaves low down
        z = prs.uniform(0.12, 0.5)
        lf = prs.choice(_WALL_LEAVES['green'])
        im = leaf_image(lf, prs.uniform(0.04, 0.07) * ppm, prs.uniform(0.8, 0.95), 0.45, (PRIVET['dark'] if prs.random() < 0.5 else PRIVET['green']), prs, flip=prs.random() < 0.5)
        cv.paste(im, (prs.uniform(0, N), N - 1 - z * ppm), prs.uniform(0, 360), shadow=0.5)
    B = cv.rgb
    # soil crust at the very bottom
    soil = np.array([0.095, 0.075, 0.055], np.float32) * (0.5 + 0.9 * pnoise(N, N, rs, 6, 8))[..., None] * base_dark
    ws = 1 - smoothstep(0.015, 0.075, Z + (pnoise(N, N, rs, 5, 6) - 0.5) * 0.05)
    B = B * (1 - ws[..., None]) + soil * ws[..., None]
    # irregular, patchy boundary between leggy base and leafy upper hedge
    u = np.arange(N, dtype=np.float32)[None, :]
    zb = 0.40 + 0.20 * (pnoise(N, 1, rs, 4, 3)[0][None, :] - 0.5) * 2.0
    zb = zb + (pnoise(N, N, rs, 5, 5) - 0.5) * 0.16
    wbase = 1.0 - smoothstep(zb - 0.045, zb + 0.045, Z)
    shade = 0.62 + 0.38 * smoothstep(zb - 0.05, zb + 0.55, Z)
    out = P * shade[..., None] * (1 - wbase[..., None]) + B * wbase[..., None]
    # overall ambient occlusion toward the ground
    out *= (0.80 + 0.20 * smoothstep(0.0, 0.9, Z))[..., None]
    save_tex(name, to_img(out))


_WALL_LEAVES = {'green': [], 'yellow': []}


def build_walls():
    g, y, _ = load_periwinkle()
    _WALL_LEAVES['green'], _WALL_LEAVES['yellow'] = g, y
    build_wall('leaf_hedge2_wall', (98, 0.50, 0.265), seed=11, roll_seed=5, yellow_amt=0.10, dead_amt=0.05)
    build_wall('leaf_hedge2_wallb', (88, 0.55, 0.31), seed=23, roll_seed=9, yellow_amt=0.20, dead_amt=0.07, base_dark=1.1)
    build_wall('leaf_hedge2_wallc', (108, 0.44, 0.215), seed=37, roll_seed=13, yellow_amt=0.06, dead_amt=0.09, base_dark=0.9)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    os.makedirs(SCRATCH, exist_ok=True)
    if what in ('hedge', 'all'):
        build_hedge_atlas()
    if what in ('wall', 'all'):
        build_walls()
