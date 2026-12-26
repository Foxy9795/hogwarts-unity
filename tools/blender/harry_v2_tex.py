"""HarryV2 texture generator (plain Python 3 + numpy + Pillow; run with `python -I tools/blender/harry_v2_tex.py [what ...]`).
Writes Assets/Art/Textures/harry_<id>/harry_<id>_diff.png (+ _nor.png tangent normal map, + _mask.png = R metallic, G occlusion, A smoothness).
`what` = eye hair skin_detail  (default: everything that does not need Blender output).  Skin / cloth bakes happen in harry_v2.py (Blender)."""
import os, sys, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
TEX = os.path.join(ROOT, 'Assets', 'Art', 'Textures')
HAIR_SRC = os.path.join(ROOT, 'Incoming', 'harry_web', 'oga_hair_alphas', 'unz')
rng = np.random.default_rng(1991)
IRIS_DEG = 25.0                  # iris edge angle from the gaze axis; harry_v2_face.make_eyes uses the same value


# ---------------------------------------------------------------- image I/O (Pillow when available, else Blender's own image API)
def imread(path):
    """-> float32 array (H, W, C) in 0..1, row 0 = TOP of the picture, raw file values (no colour management)."""
    try:
        from PIL import Image
        im = Image.open(path)
        if im.mode not in ('RGB', 'RGBA', 'L', 'LA'):
            im = im.convert('RGBA')
        a = np.asarray(im).astype(np.float32) / (65535.0 if im.mode.startswith('I;16') else 255.0)
        return a[..., None] if a.ndim == 2 else a
    except ImportError:
        import bpy
        img = bpy.data.images.load(path, check_existing=False)
        img.colorspace_settings.name = 'Non-Color'
        w, h = img.size
        buf = np.empty(w * h * img.channels, np.float32)
        img.pixels.foreach_get(buf)
        a = buf.reshape(h, w, img.channels)[::-1].copy()
        bpy.data.images.remove(img)
        return a


def imwrite(path, arr):
    """float array (H, W, C) 0..1 (row 0 = top) -> 8-bit PNG, raw values."""
    a = np.clip(arr, 0, 1)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        from PIL import Image
        mode = {1: 'L', 2: 'LA', 3: 'RGB', 4: 'RGBA'}[a.shape[2]]
        Image.fromarray((a * 255.0 + 0.5).astype(np.uint8)[..., 0] if a.shape[2] == 1 else (a * 255.0 + 0.5).astype(np.uint8), mode).save(path, optimize=True)
    except ImportError:
        import bpy
        h, w, c = a.shape
        if c < 4:
            a = np.concatenate([a, np.ones((h, w, 4 - c), np.float32)], -1) if c == 3 else np.repeat(a[..., :1], 4, -1)
        img = bpy.data.images.new('tmp_write', w, h, alpha=True, float_buffer=False)
        img.colorspace_settings.name = 'Non-Color'
        img.alpha_mode = 'CHANNEL_PACKED'
        img.pixels.foreach_set(a[::-1].astype(np.float32).reshape(-1))
        img.file_format = 'PNG'
        img.filepath_raw = path
        img.save()
        bpy.data.images.remove(img)


def save(arr, folder, name, mode=None):
    """arr float 0..1 (H,W,C) -> PNG under Assets/Art/Textures/harry_<folder>/harry_<folder>_<name>.png"""
    p = os.path.join(TEX, 'harry_' + folder, 'harry_%s_%s.png' % (folder, name))
    imwrite(p, arr)
    print('wrote', p, arr.shape)
    return p


# ---------------------------------------------------------------- noise
def _resize_smooth(g, h, w):
    """Value-noise style resize with C1 smoothstep weights (numpy only)."""
    gh, gw = g.shape
    ys = np.linspace(0, gh - 1, h, dtype=np.float32)
    i0 = np.minimum(np.floor(ys).astype(int), gh - 2)
    t = ys - i0
    t = (t * t * (3 - 2 * t))[:, None]
    rows = g[i0] * (1 - t) + g[i0 + 1] * t                 # (h, gw)
    xs = np.linspace(0, gw - 1, w, dtype=np.float32)
    j0 = np.minimum(np.floor(xs).astype(int), gw - 2)
    u = xs - j0
    u = (u * u * (3 - 2 * u))[None, :]
    return rows[:, j0] * (1 - u) + rows[:, j0 + 1] * u


def fbm(h, w, octaves=5, base=4, persistence=0.5, seed=0, aniso=(1.0, 1.0)):
    """Smooth value noise normalised to [0,1], h x w."""
    r = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gh = max(2, int(base * aniso[0] * (2 ** o)))
        gw = max(2, int(base * aniso[1] * (2 ** o)))
        g = r.random((gh, gw)).astype(np.float32)
        out += amp * _resize_smooth(g, h, w)
        tot += amp
        amp *= persistence
    out /= tot
    out = (out - out.min()) / max(1e-6, (out.max() - out.min()))
    return out


def blur(a, radius):
    """Gaussian blur (periodic edges) in the frequency domain; works on any float array (H,W)."""
    a = a.astype(np.float32)
    h, w = a.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    k = np.exp(-2.0 * (math.pi ** 2) * (radius ** 2) * (fx * fx + fy * fy)).astype(np.float32)
    return np.fft.ifft2(np.fft.fft2(a) * k).real.astype(np.float32)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def to_normal(height, strength=1.0):
    """Height map (H,W) -> tangent-space normal map RGB 0..1 (OpenGL convention: +Y up, which is what Unity expects)."""
    gy, gx = np.gradient(height.astype(np.float32))
    nx = -gx * strength
    ny = gy * strength            # image rows go down, texture v goes up
    nz = np.ones_like(nx)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / l * 0.5 + 0.5, ny / l * 0.5 + 0.5, nz / l * 0.5 + 0.5], -1)


def polar_sample(img, cx, cy, rr, ang):
    """Bilinear sample img[(angle,radius)] -> used to paint radial iris fibres.  img shape (A,R); rr in 0..1, ang in -pi..pi."""
    A, R = img.shape
    u = (ang + math.pi) / (2 * math.pi) * A
    v = np.clip(rr, 0, 0.9999) * (R - 1)
    u0 = np.floor(u).astype(int) % A
    u1 = (u0 + 1) % A
    v0 = np.floor(v).astype(int)
    v1 = np.minimum(v0 + 1, R - 1)
    fu = u - np.floor(u)
    fv = v - v0
    return (img[u0, v0] * (1 - fu) * (1 - fv) + img[u1, v0] * fu * (1 - fv) + img[u0, v1] * (1 - fu) * fv + img[u1, v1] * fu * fv)


# ---------------------------------------------------------------- eye
def make_eye(S=1024):
    """Equidistant 'gaze-axis' map: texture centre = the pole in front of the pupil, radius 0.5 = 90 degrees from the gaze axis.
    Iris radius IRIS_DEG (iris ~ 12 mm across), pupil 0.28 of the iris radius (overcast daylight)."""
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    cx = cy = (S - 1) / 2.0
    dx, dy = (x - cx) / (S / 2.0), (y - cy) / (S / 2.0)
    r = np.sqrt(dx * dx + dy * dy)                       # 1.0 at 90 degrees
    ang = np.arctan2(dy, dx)
    deg = r * 90.0
    ir = IRIS_DEG / 90.0                                 # iris radius in r units
    ri = r / ir                                          # 0 centre .. 1 limbus
    # radial fibres: noise stretched along the radius, plus a second finer layer + crypts
    A, R = 1440, 256
    f1 = fbm(A, R, octaves=5, base=40, seed=11, aniso=(1.0, 0.07))      # many angular cycles, slowly varying radially
    f2 = fbm(A, R, octaves=4, base=110, seed=12, aniso=(1.0, 0.05))
    n1 = polar_sample(f1, cx, cy, ri, ang)
    n2 = polar_sample(f2, cx, cy, ri, ang)
    fib = 0.6 * n1 + 0.4 * n2
    crypts = smoothstep(0.62, 0.78, blur(fbm(S, S, 4, 14, 0.55, seed=13), 1.2)) * smoothstep(0.25, 0.45, ri) * (1 - smoothstep(0.7, 0.9, ri))
    # colour ramp: amber collarette near the pupil, green body, dark teal-green outside, black limbal ring
    amber = np.array([0.55, 0.42, 0.12], np.float32)
    green = np.array([0.24, 0.55, 0.20], np.float32)
    deep = np.array([0.08, 0.28, 0.13], np.float32)
    limb = np.array([0.02, 0.07, 0.045], np.float32)
    wob = (polar_sample(fbm(A, R, 3, 14, seed=21, aniso=(1.0, 0.03)), cx, cy, ri * 0 + 0.5, ang) - 0.5) * 0.28    # irregular collarette edge
    t_amb = (1 - smoothstep(0.30 + wob, 0.60 + wob, ri))[..., None]
    col = green[None, None] * (1 - t_amb) + amber[None, None] * t_amb
    t_deep = smoothstep(0.55, 0.95, ri)[..., None]
    col = col * (1 - t_deep) + deep[None, None] * t_deep
    t_limb = smoothstep(0.86, 1.0, ri)[..., None]
    col = col * (1 - t_limb) + limb[None, None] * t_limb
    fibm = (0.66 + 0.80 * fib)[..., None]
    col = col * fibm
    light = smoothstep(0.62, 0.8, polar_sample(fbm(A, R, 4, 70, seed=22, aniso=(1.0, 0.04)), cx, cy, ri, ang)) * smoothstep(0.3, 0.5, ri) * (1 - smoothstep(0.8, 1.0, ri))
    col = col * (1 - 0.5 * light[..., None]) + np.array([0.62, 0.78, 0.40], np.float32)[None, None] * 0.5 * light[..., None]
    col = col * (1 - 0.45 * crypts[..., None])
    # darker ring at the pupil margin (pupillary ruff) and the pupil itself
    pr = 0.28
    ruff = smoothstep(pr - 0.03, pr + 0.06, ri) * (1 - smoothstep(pr + 0.06, pr + 0.16, ri))
    col = col * (1 - 0.35 * (1 - ruff)[..., None] * (ri < pr + 0.16)[..., None])
    pupil = 1 - smoothstep(pr - 0.015, pr + 0.015, ri)
    col = col * (1 - pupil[..., None]) + np.array([0.008, 0.008, 0.01], np.float32)[None, None] * pupil[..., None]
    iris_mask = 1 - smoothstep(0.985, 1.02, ri)
    # sclera: warm off-white, faint capillaries toward the horizontal corners, darker toward the lids (AO-like, not lighting)
    scl = np.array([0.86, 0.84, 0.81], np.float32)
    mott = fbm(S, S, 5, 6, 0.55, seed=14)
    sc = scl[None, None] * (0.93 + 0.12 * mott[..., None])
    sc[..., 1] *= 0.995
    sc[..., 2] *= 0.985
    corner = np.abs(np.cos(ang)) ** 1.5 * smoothstep(0.35, 0.85, r)
    vn = fbm(S, S, 6, 9, 0.6, seed=15, aniso=(1.0, 2.5))
    veins = 1 - smoothstep(0.0, 0.028, np.abs(vn - 0.5))
    redd = (corner * (0.10 + 0.55 * veins) * 0.5)[..., None]
    sc = sc * (1 - redd) + np.array([0.70, 0.30, 0.27], np.float32)[None, None] * redd
    sc = sc * (1 - 0.22 * smoothstep(0.78, 1.15, r)[..., None])
    diff = sc * (1 - iris_mask[..., None]) + col * iris_mask[..., None]
    # tiny darkening of the limbus boundary on the sclera side
    diff = diff * (1 - 0.18 * (smoothstep(0.96, 1.06, ri) * (1 - smoothstep(1.06, 1.25, ri)))[..., None])
    # mask: R metallic 0, G occlusion (sclera periphery 0.7), B 0, A smoothness (cornea 0.93, sclera 0.80)
    smooth = 0.80 + 0.13 * iris_mask
    occl = 1.0 - 0.30 * smoothstep(0.75, 1.1, r) * (1 - iris_mask)
    mask = np.stack([np.zeros_like(r), occl, np.zeros_like(r), smooth], -1)
    save(diff, 'eye', 'diff')
    save(mask, 'eye', 'mask', 'RGBA')
    return diff


# ---------------------------------------------------------------- driver
if __name__ == '__main__':
    todo = sys.argv[1:] or ['eye']
    if 'eye' in todo:
        make_eye()
