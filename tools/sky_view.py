"""Render perspective crops (what the player camera would see) of equirect .hdr skies, ACES tone mapped.

Usage (with -I):  python -I tools/sky_view.py <out.png> <exposure_mode> <fov_deg> <pitch_deg> <az0,az1,az2..> file.hdr [file2.hdr ...]
exposure_mode: 'auto' (normalise each sky so cosine-weighted upper-hemisphere mean -> 0.30 display linear) or a number (fixed multiplier)
One row per file, one column per azimuth (image azimuth degrees).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sky_hdr as H  # noqa: E402


def sample(rgb, d):
    h, w, _ = rgb.shape
    az = np.arctan2(-d[..., 2], d[..., 0])
    el = np.arcsin(np.clip(d[..., 1], -1, 1))
    u = (az / (2 * np.pi) + 0.5) * w - 0.5
    v = (0.5 - el / np.pi) * h - 0.5
    x0 = np.floor(u).astype(int)
    y0 = np.clip(np.floor(v).astype(int), 0, h - 2)
    fx = (u - x0)[..., None]
    fy = (v - y0)[..., None]
    x0 %= w
    x1 = (x0 + 1) % w
    y1 = y0 + 1
    return (rgb[y0, x0] * (1 - fx) + rgb[y0, x1] * fx) * (1 - fy) + (rgb[y1, x0] * (1 - fx) + rgb[y1, x1] * fx) * fy


def camera_dirs(w, h, fov, az0, pitch):
    f = (w / 2) / np.tan(np.radians(fov) / 2)
    xs = (np.arange(w) + 0.5 - w / 2) / f
    ys = -(np.arange(h) + 0.5 - h / 2) / f
    X, Y = np.meshgrid(xs, ys)
    cam = np.stack([X, Y, np.ones_like(X)], -1)
    cam /= np.linalg.norm(cam, axis=-1, keepdims=True)
    p = np.radians(pitch)
    # pitch up around camera x axis
    y = cam[..., 1] * np.cos(p) + cam[..., 2] * np.sin(p)
    z = -cam[..., 1] * np.sin(p) + cam[..., 2] * np.cos(p)
    cam = np.stack([cam[..., 0], y, z], -1)
    a = np.radians(az0)
    fwd_az = np.array([np.cos(a), 0, -np.sin(a)])
    right = np.array([np.sin(a), 0, np.cos(a)])  # to the right of forward, y up
    d = cam[..., 0:1] * right + cam[..., 1:2] * np.array([0, 1, 0]) + cam[..., 2:3] * fwd_az
    return d


def render(rgb, fov, pitch, az0, k, w=480, h=300):
    d = camera_dirs(w, h, fov, az0, pitch)
    img = sample(rgb, d)
    return Image.fromarray(H.to_srgb8(H.aces(img * k)))


def auto_k(rgb):
    h, w, _ = rgb.shape
    L = H.luminance(rgb)
    EL, AZ, wgt = H.grid(h, w)
    cosw = np.where(EL > 0, np.sin(EL), 0) * wgt
    return 0.30 / ((L * cosw).sum() / cosw.sum())


if __name__ == "__main__":
    out, mode, fov, pitch = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
    azs = [float(x) for x in sys.argv[5].split(",")]
    files = sys.argv[6:]
    rows = []
    for p in files:
        rgb = H.read_hdr(p)
        k = auto_k(rgb) if mode == "auto" else float(mode)
        row = Image.new("RGB", (480 * len(azs), 300))
        for i, a in enumerate(azs):
            row.paste(render(rgb, fov, pitch, a, k), (480 * i, 0))
        ImageDraw.Draw(row).text((4, 4), os.path.basename(p).replace(".hdr", ""), fill=(255, 255, 0))
        rows.append(row)
    sheet = Image.new("RGB", (rows[0].width, sum(r.height for r in rows)))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height
    sheet.save(out)
