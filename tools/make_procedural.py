"""Procedural textures: leaf atlases (RGBA, 4x4 leaves) for hedge/tree foliage, and a macro-variation map that breaks up
texture tiling (used as a URP detail albedo, mid-grey = neutral). Run: python tools/make_procedural.py"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Assets', 'Art')
rng = random.Random(11)


def leaf_cell(size, base, spread, pointed, supersample=4):
    s = size * supersample
    img = Image.new('RGBA', (s, s), (int(base[0]), int(base[1]), int(base[2]), 0))      # pad transparent texels with the leaf colour: no dark fringe
    d = ImageDraw.Draw(img)
    ang = rng.uniform(-0.35, 0.35)
    L, Wd = s * rng.uniform(0.40, 0.46), s * rng.uniform(0.17, 0.24)
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        x = math.cos(t) * L * (1 + pointed * math.cos(t) * 0.5)
        y = math.sin(t) * Wd * (1 - 0.25 * math.cos(t))
        xr = x * math.cos(ang) - y * math.sin(ang)
        yr = x * math.sin(ang) + y * math.cos(ang)
        pts.append((s / 2 + xr, s / 2 + yr))
    col = tuple(int(max(0, min(255, c + rng.uniform(-spread, spread)))) for c in base) + (255,)
    d.polygon(pts, fill=col)
    # lighter midrib and veins
    light = tuple(min(255, c + 38) for c in col[:3]) + (255,)
    d.line([(s / 2 - L * math.cos(ang), s / 2 - L * math.sin(ang)), (s / 2 + L * math.cos(ang), s / 2 + L * math.sin(ang))], fill=light, width=max(2, s // 90))
    for k in (-0.5, -0.2, 0.15, 0.45):
        cx, cy = s / 2 + L * k * math.cos(ang), s / 2 + L * k * math.sin(ang)
        for sgn in (-1, 1):
            ex = cx + math.cos(ang + sgn * 0.9) * Wd * 0.8
            ey = cy + math.sin(ang + sgn * 0.9) * Wd * 0.8
            d.line([(cx, cy), (ex, ey)], fill=tuple(min(255, c + 18) for c in col[:3]) + (255,), width=max(1, s // 160))
    # darker rim for depth
    img = img.filter(ImageFilter.GaussianBlur(supersample * 0.5))
    return img.resize((size, size), Image.LANCZOS)


def atlas(name, base, spread, pointed, cell=128, n=4):
    out = Image.new('RGBA', (cell * n, cell * n), (0, 0, 0, 0))
    for r in range(n):
        for c in range(n):
            out.paste(leaf_cell(cell, base, spread, pointed), (c * cell, r * cell))
    d = os.path.join(ROOT, 'Textures', name)
    os.makedirs(d, exist_ok=True)
    out.save(os.path.join(d, f'{name}_diff.png'))
    # flat normal + soft smoothness mask so the shared material pipeline finds the same file names
    print('wrote', name)


def macro_noise():
    n = 512
    acc = np.zeros((n, n, 3), dtype=np.float32)
    for octave, amp in ((4, 0.55), (8, 0.3), (16, 0.15)):
        g = np.random.RandomState(octave).rand(octave, octave, 3).astype(np.float32)
        big = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), dtype=np.float32) / 255.0
        acc += (big - 0.5) * amp
    # keep it mostly luminance variation with a slight warm/cool tint
    lum = acc.mean(axis=2, keepdims=True)
    out = np.repeat(0.5 + 0.55 * lum, 3, axis=2)                       # luminance only: no purple/pink patches on asphalt
    out = np.clip(out, 0.30, 0.70)
    # make it tile seamlessly by blending with its own wrapped copy
    w = np.hanning(n)[:, None, None] * np.hanning(n)[None, :, None]
    shifted = np.roll(np.roll(out, n // 2, 0), n // 2, 1)
    out = out * w + shifted * (1 - w)
    d = os.path.join(ROOT, 'Detail')
    os.makedirs(d, exist_ok=True)
    Image.fromarray((out * 255).astype(np.uint8), 'RGB').save(os.path.join(d, 'macro_noise.png'))
    print('wrote macro_noise')


def street_sign(name, line1, line2=''):
    from PIL import ImageFont
    W, H = 1024, 280
    img = Image.new('RGB', (W, H), (232, 230, 220))
    d = ImageDraw.Draw(img)
    d.rectangle([6, 6, W - 7, H - 7], outline=(20, 20, 24), width=8)
    try:
        big = ImageFont.truetype('arialbd.ttf', 130)
        small = ImageFont.truetype('arialbd.ttf', 46)
    except Exception:
        big = ImageFont.load_default(130)
        small = ImageFont.load_default(46)
    w = d.textlength(line1, font=big)
    d.text(((W - w) / 2, 28), line1, fill=(18, 18, 22), font=big)
    w2 = d.textlength(line2, font=small)
    d.text(((W - w2) / 2, 190), line2, fill=(18, 18, 22), font=small)
    dd = os.path.join(ROOT, 'Textures', name)
    os.makedirs(dd, exist_ok=True)
    img.save(os.path.join(dd, f'{name}_diff.png'))
    print('wrote', name)


if __name__ == '__main__':
    street_sign('sign_privet_drive', 'PRIVET DRIVE')
    street_sign('sign_wisteria_walk', 'WISTERIA WALK')
    street_sign('sign_privet_drive', 'PRIVET DRIVE')
    street_sign('sign_magnolia_crescent', 'MAGNOLIA CRESCENT')
    atlas('leaf_hedge', (62, 108, 46), 14, 0.35)     # clipped privet: dark glossy green
    atlas('leaf_tree', (66, 104, 36), 22, 0.2)      # mixed lime/cherry greens
    atlas('leaf_tree_b', (104, 134, 50), 22, 0.2)   # a lighter lime species
    macro_noise()


# ---------------------------------------------------------------------------------------------------- v4 additions
def lawn():
    # Real photographed grass (leafy_grass) keeps ALL its detail and variation; only its hue is pushed toward green in
    # soft patches, so living green dominates but dry/brown tufts still show through (like a real British lawn).
    src = os.path.join(ROOT, 'Textures', 'leafy_grass')
    dst = os.path.join(ROOT, 'Textures', 'lawn_grass')
    os.makedirs(dst, exist_ok=True)
    img = Image.open(os.path.join(src, 'leafy_grass_diff.jpg')).convert('RGB')
    n = img.size[0]
    hsv = np.asarray(img.convert('HSV'), dtype=np.float32) / 255.0
    rs = np.random.RandomState(8)
    def field(k):
        # smooth, non-boxy noise: random grid -> upscale -> gaussian blur (bicubic alone leaves rectangular patches)
        g = (rs.rand(k, k) * 255).astype(np.uint8)
        im = Image.fromarray(g).resize((n, n), Image.BICUBIC).filter(ImageFilter.GaussianBlur(radius=n / (k * 1.6)))
        return np.asarray(im, dtype=np.float32) / 255.0
    mask = 0.55 * field(5) + 0.30 * field(14) + 0.15 * field(40)
    mask = np.clip((mask - 0.25) * 2.0, 0.0, 1.0)                # 0 = leave dry, 1 = fully green
    green = 0.95 * mask + 0.50                                    # most of the lawn is green, some dry patches remain
    target_h = 0.24                                              # yellow-green to green
    h = hsv[..., 0] * (1 - green) + target_h * green
    sat = np.clip(hsv[..., 1] * (1 - green) + (0.40 + 0.12 * mask) * green, 0, 1)
    val = np.clip(hsv[..., 2] * (0.80 + 0.08 * mask), 0, 1)
    out = np.stack([h, sat, val], axis=-1)
    rgb = Image.fromarray((out * 255).astype(np.uint8), 'HSV').convert('RGB')
    ra = np.asarray(rgb, dtype=np.float32)
    xs = np.arange(n, dtype=np.float32)[None, :, None] / n
    ra *= 1.0 + 0.06 * np.sin(xs * 2 * np.pi * 4)                      # mown stripes, 4 per tile: a neat lawn
    rgb = Image.fromarray(np.clip(ra, 0, 255).astype(np.uint8))
    rgb.save(os.path.join(dst, 'lawn_grass_diff.jpg'), quality=93)
    for suffix in ('nor', 'arm'):
        for ext in ('jpg', 'png'):
            f = os.path.join(src, f'leafy_grass_{suffix}.{ext}')
            if os.path.exists(f):
                Image.open(f).save(os.path.join(dst, f'lawn_grass_{suffix}.{ext}'))
    print('wrote lawn_grass')


def grass_atlas(name='leaf_grass', cell=128, n=4):
    # 4x4 atlas of grass tufts (blades fanning up from the bottom of each cell), alpha cutout.
    out = Image.new('RGBA', (cell * n, cell * n), (0, 0, 0, 0))
    for r in range(n):
        for c in range(n):
            s = cell * 4
            img = Image.new('RGBA', (s, s), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            for _ in range(rng.randint(9, 15)):
                x0 = s * rng.uniform(0.25, 0.75)
                lean = rng.uniform(-0.28, 0.28) * s
                h = s * rng.uniform(0.55, 0.95)
                w = s * rng.uniform(0.018, 0.035)
                col = (int(rng.uniform(78, 108)), int(rng.uniform(100, 128)), int(rng.uniform(42, 62)), 255)
                pts = [(x0 - w, s), (x0 + w, s), (x0 + lean * 0.6 + w * 0.4, s - h * 0.6), (x0 + lean, s - h)]
                d.polygon(pts, fill=col)
            img = img.filter(ImageFilter.GaussianBlur(1.2)).resize((cell, cell), Image.LANCZOS)
            out.paste(img, (c * cell, r * cell))
    d = os.path.join(ROOT, 'Textures', name)
    os.makedirs(d, exist_ok=True)
    out.save(os.path.join(d, f'{name}_diff.png'))
    print('wrote', name)


def _font(sz):
    from PIL import ImageFont
    try:
        return ImageFont.truetype('arialbd.ttf', sz)
    except Exception:
        return ImageFont.load_default(sz)


def road_signs():
    S = 512
    red, black, white, blue = (200, 20, 28), (20, 20, 22), (236, 234, 226), (18, 70, 160)
    def save(name, img):
        dd = os.path.join(ROOT, 'Textures', name)
        os.makedirs(dd, exist_ok=True)
        img.save(os.path.join(dd, f'{name}_diff.png'))
        print('wrote', name)
    # 20 mph roundel
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.ellipse([4, 4, S - 5, S - 5], fill=red + (255,)); d.ellipse([S * 0.11, S * 0.11, S * 0.89, S * 0.89], fill=white + (255,))
    f = _font(250); t = '30'; w = d.textlength(t, font=f)
    d.text(((S - w) / 2, S * 0.20), t, fill=black, font=f)
    save('sign_30mph', img)
    # give way (point-down triangle), drawn to fill its bounding box exactly
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.polygon([(2, 2), (S - 3, 2), (S / 2, S - 3)], fill=red + (255,))
    d.polygon([(S * 0.13, S * 0.10), (S * 0.87, S * 0.10), (S / 2, S * 0.70)], fill=white + (255,))
    save('sign_giveway', img)
    # no through road: blue square, red top bar, white stem
    img = Image.new('RGBA', (S, S), blue + (255,)); d = ImageDraw.Draw(img)
    d.rectangle([6, 6, S - 7, S - 7], outline=white, width=10)
    d.rectangle([S * 0.22, S * 0.22, S * 0.78, S * 0.38], fill=red); d.rectangle([S * 0.44, S * 0.38, S * 0.56, S * 0.80], fill=white)
    save('sign_nothrough', img)
    # zebra crossing warning (triangle apex up with a simple pedestrian)
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.polygon([(S / 2, 2), (S - 3, S - 3), (2, S - 3)], fill=red + (255,))
    d.polygon([(S / 2, S * 0.17), (S * 0.87, S * 0.88), (S * 0.13, S * 0.88)], fill=white + (255,))
    d.ellipse([S * 0.45, S * 0.40, S * 0.55, S * 0.50], fill=black)
    d.line([(S / 2, S * 0.50), (S / 2, S * 0.68)], fill=black, width=18); d.line([(S / 2, S * 0.68), (S * 0.43, S * 0.82)], fill=black, width=14)
    d.line([(S / 2, S * 0.68), (S * 0.57, S * 0.82)], fill=black, width=14); d.line([(S * 0.40, S * 0.58), (S * 0.60, S * 0.54)], fill=black, width=14)
    save('sign_zebra', img)


if __name__ == '__main__' and True:
    lawn()
    grass_atlas()
    road_signs()


def number_plate(name='sign_number4', text='4'):
    S = 256
    img = Image.new('RGB', (S, S), (44, 34, 24))
    d = ImageDraw.Draw(img)
    d.rectangle([8, 8, S - 9, S - 9], outline=(176, 140, 58), width=6)
    f = _font(190)
    w = d.textlength(text, font=f)
    d.text(((S - w) / 2, 22), text, fill=(214, 176, 74), font=f)
    dd = os.path.join(ROOT, 'Textures', name)
    os.makedirs(dd, exist_ok=True)
    img.save(os.path.join(dd, f'{name}_diff.png'))
    print('wrote', name)


if __name__ == '__main__':
    number_plate()


def cat_fur():
    n = 256
    rs = np.random.RandomState(5)
    base = np.zeros((n, n, 3), np.float32) + np.array([158, 126, 88], np.float32)
    noise = np.asarray(Image.fromarray((rs.rand(32, 32) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32)[..., None] / 255.0
    base *= 0.86 + 0.28 * noise
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    for x in range(0, n, 20):                                    # classic tabby: broken dark vertical stripes
        w = rs.randint(8, 12)
        xx = x + rs.randint(-4, 4)
        y = rs.randint(0, 20)
        while y < n:
            ln = rs.randint(40, 110)
            d.polygon([(xx, y), (xx + w, y + 6), (xx + w * 0.7, y + ln), (xx - 2, y + ln - 4)], fill=(46, 32, 22))
            y += ln + rs.randint(4, 12)
    img = img.filter(ImageFilter.GaussianBlur(1.1))
    dd = os.path.join(ROOT, 'Textures', 'cat_fur')
    os.makedirs(dd, exist_ok=True)
    img.save(os.path.join(dd, 'cat_fur_diff.png'))
    print('wrote cat_fur')


if __name__ == '__main__':
    cat_fur()


# ----------------------------------------------------------------------------- weathering decals (moss, damp, rain streaks, lichen)
def _fbm(w, h, rs, octaves=6, base=4):
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        cw, ch = max(2, base * 2 ** o), max(2, int(base * 2 ** o * h / w) + 1)
        a = np.asarray(Image.fromarray((rs.rand(ch, cw) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255.0
        out += a * amp
        tot += amp
        amp *= 0.55
    return out / tot


def _save_decal(name, rgba):
    dd = os.path.join(ROOT, 'Textures', name)
    os.makedirs(dd, exist_ok=True)
    Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), 'RGBA').save(os.path.join(dd, f'{name}_diff.png'))
    print('wrote', name)


def weathering_decals():
    rs = np.random.RandomState(21)
    W, H = 1024, 256
    v = np.linspace(0, 1, H, dtype=np.float32)[::-1][:, None]          # image row 0 = top (v=1), bottom = ground (v=0)
    # moss on wall bases: dense clumps at the bottom, ragged edge higher up, patchy
    n1, n2, n3 = _fbm(W, H, rs, 6, 8), _fbm(W, H, rs, 5, 24), _fbm(W, H, rs, 4, 5)
    field = 1.05 - 1.7 * v + 0.9 * (n1 - 0.5) + 0.35 * (n3 - 0.5)
    a = np.clip((field - 0.40) * 6.0, 0, 1)
    edge = np.clip((field - 0.5) * 8, 0, 1)
    base = np.stack([40 + 34 * n2, 50 + 30 * n2, 26 + 14 * n2], -1) * (0.55 + 0.6 * edge[..., None]) * (0.8 + 0.35 * n1[..., None])
    _save_decal('sign_decal_moss', np.dstack([base, a * 255]))
    # damp rising from the ground: soft dark band (alpha blended)
    n = _fbm(W, H, rs, 6, 6)
    field = np.clip((0.55 - v) * 1.9 + 0.5 * (n - 0.5), 0, 1)
    col = np.dstack([np.full((H, W), 22, np.float32), np.full((H, W), 24, np.float32), np.full((H, W), 19, np.float32)])
    _save_decal('sign_decal_damp', np.dstack([col, field * 105]))
    # rain streaks below sills and gutters: dark vertical runs, strongest at the top
    cols = _fbm(W, 4, rs, 7, 20)[0]
    cols = np.clip((cols - 0.35) * 2.4, 0, 1)
    nn = _fbm(W, H, rs, 5, 40)
    field = cols[None, :] * (v ** 1.2) * np.clip((1.0 - v) * 9.0, 0, 1) * (0.55 + 0.9 * nn)
    field = np.asarray(Image.fromarray((np.clip(field, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255.0
    g = np.stack([np.full((H, W), 26, np.float32), np.full((H, W), 28, np.float32), np.full((H, W), 22, np.float32)], -1)
    _save_decal('sign_decal_grime', np.dstack([g, np.clip(field * 1.3, 0, 1) * 85]))
    # lichen / algae speckle for coping, roofs and fence tops: yellow-grey crusts and green film
    S = 512
    rs2 = np.random.RandomState(8)
    a_n, b_n, c_n = _fbm(S, S, rs2, 6, 6), _fbm(S, S, rs2, 5, 28), _fbm(S, S, rs2, 4, 4)
    fld = (b_n - 0.5) * 1.2 + (c_n - 0.5) * 0.9
    alpha = np.clip((fld - 0.30) * 9.0, 0, 1)
    mix = (a_n > 0.55)[..., None]
    crust = np.where(mix, np.array([104, 98, 70], np.float32), np.array([60, 72, 48], np.float32)) * (0.7 + 0.4 * b_n[..., None])
    _save_decal('sign_decal_lichen', np.dstack([crust, alpha * 255]))
    # horizontal moss patch (kerbs, pavement joints, coping tops): irregular blob
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    d = np.sqrt(((xx - 0.5) * 1.0) ** 2 + ((yy - 0.5) * 1.0) ** 2) * 2.0
    n = _fbm(S, S, rs2, 6, 6)
    fld = 1.0 - d * 1.15 + 0.7 * (n - 0.5)
    alpha = np.clip((fld - 0.28) * 7.0, 0, 1)
    n2 = _fbm(S, S, rs2, 5, 30)
    moss = np.stack([38 + 34 * n2, 50 + 32 * n2, 24 + 14 * n2], -1) * (0.6 + 0.6 * np.clip(fld, 0, 1)[..., None])
    _save_decal('sign_decal_patch', np.dstack([moss, alpha * 255]))


def road_wear():
    """Worn wheel tracks (long, soft, dark) and oil/damp stains for the tarmac."""
    rs = np.random.RandomState(33)
    W, H = 128, 512
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = xx / W, yy / H
    across = np.exp(-((u - 0.5) / 0.22) ** 2)
    along = np.clip(np.minimum(v, 1 - v) * 6, 0, 1)
    n = _fbm(W, H, rs, 5, 6)
    a = across * along * (0.55 + 0.9 * n) * 62
    col = np.zeros((H, W, 3), np.float32) + np.array([18, 18, 20], np.float32)
    _save_decal('sign_decal_track', np.dstack([col, a]))
    S = 256
    rs2 = np.random.RandomState(34)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    d = np.sqrt((xx - 0.5) ** 2 + (yy - 0.5) ** 2) * 2.0
    n2 = _fbm(S, S, rs2, 5, 5)
    f = np.clip(1.0 - d * 1.1 + 0.9 * (n2 - 0.5), 0, 1)
    col = np.zeros((S, S, 3), np.float32) + np.array([16, 15, 17], np.float32)
    _save_decal('sign_decal_stain', np.dstack([col, f ** 1.4 * 150]))


def blob_shadow():
    S = 256
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    d = np.sqrt((xx - 0.5) ** 2 + (yy - 0.5) ** 2) * 2.0
    a = np.clip(1.0 - d, 0, 1) ** 1.6
    col = np.zeros((S, S, 3), np.float32) + np.array([14, 15, 18], np.float32)
    _save_decal('sign_decal_blob', np.dstack([col, a * 175]))


if __name__ == '__main__':
    weathering_decals()
    blob_shadow()
    road_wear()
