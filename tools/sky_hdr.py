"""Small numpy-only Radiance .hdr reader/writer and equirect helpers (no external deps except numpy, PIL for PNG).

Conventions used everywhere in the sky_* tools:
  image u in [0,1] left->right, v in [0,1] top->bottom.  azimuth a = (u-0.5)*360 deg, elevation e = (0.5-v)*180 deg.
  Unity Skybox/Panoramic with _Rotation=0 maps image azimuth a to compass bearing 90+a (+X = east, +Z = north), see NOTES.md.
"""
import numpy as np


def read_hdr(path):
    with open(path, "rb") as f:
        data = f.read()
    # header: lines until blank line, then resolution line
    pos = 0
    hdr_lines = []
    while True:
        e = data.index(b"\n", pos)
        line = data[pos:e]
        pos = e + 1
        if line.strip() == b"":
            break
        hdr_lines.append(line)
    e = data.index(b"\n", pos)
    res = data[pos:e].split()
    pos = e + 1
    assert res[0] == b"-Y" and res[2] == b"+X", res
    h, w = int(res[1]), int(res[3])
    out = np.zeros((h, w, 4), np.uint8)
    buf = np.frombuffer(data, np.uint8)
    n = len(buf)
    for y in range(h):
        if pos + 4 <= n and buf[pos] == 2 and buf[pos + 1] == 2 and ((int(buf[pos + 2]) << 8) | int(buf[pos + 3])) == w:
            pos += 4
            for c in range(4):
                x = 0
                row = out[y, :, c]
                while x < w:
                    cnt = int(buf[pos])
                    pos += 1
                    if cnt > 128:
                        cnt -= 128
                        row[x:x + cnt] = buf[pos]
                        pos += 1
                    else:
                        row[x:x + cnt] = buf[pos:pos + cnt]
                        pos += cnt
                    x += cnt
        else:  # flat (uncompressed) scanline
            out[y] = buf[pos:pos + 4 * w].reshape(w, 4)
            pos += 4 * w
    e_ = out[..., 3].astype(np.int32)
    scale = np.where(e_ == 0, 0.0, np.ldexp(1.0, e_ - (128 + 8))).astype(np.float32)
    rgb = out[..., :3].astype(np.float32) * scale[..., None]
    return rgb


def _enc_channel(row):
    """Radiance new-style RLE for one channel of one scanline (port of fwritecolrs)."""
    n = len(row)
    out = bytearray()
    cur = 0
    r = row.tolist()
    while cur < n:
        beg = cur
        run = old_run = 0
        while run < 4 and beg < n:
            beg += run
            old_run = run
            run = 1
            v = r[beg] if beg < n else None
            while beg + run < n and run < 127 and r[beg + run] == v:
                run += 1
        if old_run > 1 and old_run == beg - cur:
            out.append(128 + old_run)
            out.append(r[cur])
            cur = beg
        while cur < beg:
            k = min(128, beg - cur)
            out.append(k)
            out += bytes(r[cur:cur + k])
            cur += k
        if run >= 4:
            out.append(128 + run)
            out.append(r[beg])
            cur += run
    return out


def write_hdr(path, img):
    """Write float RGB (h,w,3) as RLE-compressed Radiance RGBE."""
    img = np.maximum(img.astype(np.float32), 0.0)
    h, w, _ = img.shape
    mx = img.max(axis=2)
    m, ex = np.frexp(mx)
    ok = mx > 1e-32
    scale = np.where(ok, m * 256.0 / np.where(ok, mx, 1.0), 0.0)
    rgbe = np.zeros((h, w, 4), np.uint8)
    rgbe[..., :3] = np.clip(img * scale[..., None], 0, 255).astype(np.uint8)
    rgbe[..., 3] = np.where(ok, ex + 128, 0).astype(np.uint8)
    with open(path, "wb") as f:
        f.write(b"#?RADIANCE\n# sky_hdr.py\nFORMAT=32-bit_rle_rgbe\n\n" + (b"-Y %d +X %d\n" % (h, w)))
        for y in range(h):
            f.write(bytes([2, 2, (w >> 8) & 255, w & 255]))
            for c in range(4):
                f.write(bytes(_enc_channel(rgbe[y, :, c])))


def luminance(rgb):
    return rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722


def grid(h, w):
    """Return elevation (rad), azimuth (rad), solid angle weights (h,w) for an equirect image."""
    v = (np.arange(h) + 0.5) / h
    u = (np.arange(w) + 0.5) / w
    el = (0.5 - v) * np.pi
    az = (u - 0.5) * 2 * np.pi
    EL, AZ = np.meshgrid(el, az, indexing="ij")
    wgt = np.cos(EL) * (np.pi / h) * (2 * np.pi / w)
    return EL, AZ, wgt.astype(np.float64)


def aces(x):
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)


def to_srgb8(lin):
    lin = np.clip(lin, 0, 1)
    s = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055)
    return (s * 255 + 0.5).astype(np.uint8)
