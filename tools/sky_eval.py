"""Evaluate equirect .hdr skies: stats + tone-mapped previews + contact sheets.

Usage (always with -I):  python -I tools/sky_eval.py <outdir> <label> file1.hdr file2.hdr ...
Writes <outdir>/<name>.png (tone mapped, auto exposed), <outdir>/<label>_sheet_N.png and <outdir>/<label>_stats.json
Stats (all linear, in the HDRI's own units; ratios are what matter):
  Lup_cos   cosine-weighted mean radiance of the upper hemisphere (= what a +Y facing white surface gets from ambient)
  Lzen/Lhor zenith cap (<10 deg off zenith) vs horizon band (3-12 deg elevation) mean luminance and their ratio
  patch     brightest blob (lobe-smoothed) azimuth (image coords), elevation, peak/mean, share of irradiance it carries
  cct       correlated colour temperature of the upper-hemisphere mean (McCamy)
  struct    std-dev of log2 luminance after removing the low-frequency gradient, elevation 12-80 deg (cloud structure)
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sky_hdr as H  # noqa: E402


def box_blur(a, k):
    # separable box blur with wrap in x, edge in y
    pad = k // 2
    ap = np.concatenate([a[:, -pad:], a, a[:, :pad]], axis=1)
    cs = np.cumsum(ap, axis=1, dtype=np.float64)
    cs = np.concatenate([np.zeros((a.shape[0], 1)), cs], axis=1)
    a = (cs[:, k:] - cs[:, :-k])[:, : a.shape[1]] / k
    ap = np.pad(a, ((pad, pad), (0, 0)), mode="edge")
    cs = np.cumsum(ap, axis=0, dtype=np.float64)
    cs = np.concatenate([np.zeros((1, a.shape[1])), cs], axis=0)
    return (cs[k:] - cs[:-k])[: a.shape[0]] / k


def downsample(img, f):
    h, w = img.shape[:2]
    h2, w2 = h // f * f, w // f * f
    return img[:h2, :w2].reshape(h2 // f, f, w2 // f, f, -1).mean(axis=(1, 3))


def mccamy(rgb):
    r, g, b = rgb
    X = 0.4124 * r + 0.3576 * g + 0.1805 * b
    Y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    Z = 0.0193 * r + 0.1192 * g + 0.9505 * b
    s = X + Y + Z
    x, y = X / s, Y / s
    n = (x - 0.3320) / (0.1858 - y)
    return 449 * n ** 3 + 3525 * n ** 2 + 6823.3 * n + 5520.33


def dirs(el, az):
    # y up, image azimuth a -> (cos a, sin(el)..) ; only relative angles matter here
    c = np.cos(el)
    return np.stack([c * np.cos(az), np.sin(el), -c * np.sin(az)], axis=-1)


def analyse(path):
    rgb = H.read_hdr(path)
    h, w, _ = rgb.shape
    L = H.luminance(rgb).astype(np.float64)
    EL, AZ, wgt = H.grid(h, w)
    up = EL > 0
    st = {"file": os.path.basename(path), "size": [w, h]}
    st["L_mean_all"] = float((L * wgt).sum() / wgt.sum())
    st["L_mean_up"] = float((L * wgt)[up].sum() / wgt[up].sum())
    cosw = np.where(up, np.sin(EL), 0) * wgt
    st["Lup_cos"] = float((L * cosw).sum() / cosw.sum())
    dn = EL < 0
    cosd = np.where(dn, -np.sin(EL), 0) * wgt
    st["Ldown_cos"] = float((L * cosd).sum() / cosd.sum())
    zen = EL > math.radians(80)
    hor = (EL > math.radians(3)) & (EL < math.radians(12))
    st["Lzen"] = float((L * wgt)[zen].sum() / wgt[zen].sum())
    st["Lhor"] = float((L * wgt)[hor].sum() / wgt[hor].sum())
    st["zen_hor_ratio"] = st["Lzen"] / max(st["Lhor"], 1e-9)
    # horizon azimuthal variation
    band = L[hor].reshape(-1, w) if False else None
    rows = np.where((np.abs(EL[:, 0]) > 0) & (EL[:, 0] > math.radians(3)) & (EL[:, 0] < math.radians(12)))[0]
    hb = L[rows].mean(axis=0)
    st["horizon_az_cv"] = float(hb.std() / hb.mean())
    # percentiles of upper hemisphere
    lu = L[up]
    st["p50"], st["p99"], st["p999"], st["max"] = [float(np.percentile(lu, q)) for q in (50, 99, 99.9)] + [float(lu.max())]
    # bright patch via lobe smoothing on 128x64
    f = max(1, w // 128)
    Ls = downsample(L[..., None], f)[..., 0]
    hs, ws = Ls.shape
    ELs, AZs, wgts = H.grid(hs, ws)
    D = dirs(ELs, AZs).reshape(-1, 3).astype(np.float32)
    Lf = Ls.reshape(-1).astype(np.float32)
    wf = wgts.reshape(-1).astype(np.float32)
    elf = ELs.reshape(-1)
    lobe_pow = 48.0  # ~ +-17 deg
    best = (-1, 0)
    sm = np.zeros(len(Lf), np.float32)
    cand = np.where(elf > math.radians(2))[0]
    for i0 in range(0, len(cand), 1024):
        idx = cand[i0:i0 + 1024]
        d = np.maximum(D[idx] @ D.T, 0)
        d = d * d * d
        d = d * d
        d = d * d
        d = d * d  # x**48
        sm[idx] = (d * (Lf * wf)[None, :]).sum(1) / (d * wf[None, :]).sum(1)
    ib = int(np.argmax(sm))
    pel, paz = math.degrees(elf[ib]), math.degrees(AZs.reshape(-1)[ib])
    st["patch_az_img"] = paz
    st["patch_el"] = pel
    st["patch_peak_over_up_mean"] = float(sm[ib] / st["L_mean_up"])
    # share of upper hemisphere irradiance carried by the patch above its local background
    cosang = D @ D[ib]
    ang = np.degrees(np.arccos(np.clip(cosang, -1, 1)))
    disc = (ang < 18) & (elf > 0)
    ann = (ang > 30) & (ang < 50) & (elf > 0)
    bg = np.median(Lf[ann]) if ann.any() else np.median(Lf)
    ys = np.where(elf > 0, np.sin(elf), 0)
    excess = np.maximum(Lf - bg, 0) * wf * ys
    tot = (Lf * wf * ys).sum()
    st["patch_irradiance_share"] = float(excess[disc].sum() / tot)
    st["patch_excess_over_bg"] = float(sm[ib] / max(bg, 1e-9))
    # colour
    mw = (cosw[..., None] * rgb).sum(axis=(0, 1)) / cosw.sum()
    st["rgb_up_mean"] = [float(x) for x in mw]
    st["cct_up"] = float(mccamy(mw))
    zrgb = (rgb * (wgt * zen)[..., None]).sum(axis=(0, 1)) / (wgt * zen).sum()
    hrgb = (rgb * (wgt * hor)[..., None]).sum(axis=(0, 1)) / (wgt * hor).sum()
    st["cct_zenith"], st["cct_horizon"] = float(mccamy(zrgb)), float(mccamy(hrgb))
    st["rgb_zenith_norm"] = [float(x) for x in zrgb / zrgb.sum() * 3]
    st["rgb_horizon_norm"] = [float(x) for x in hrgb / hrgb.sum() * 3]
    # cloud structure
    lg = np.log2(np.maximum(Ls, 1e-4))
    low = box_blur(lg, 17)
    hp = lg - low
    sel = (ELs > math.radians(12)) & (ELs < math.radians(80))
    st["struct"] = float(hp[sel].std())
    # "non-sky" horizon obstruction: fraction of 2-20 deg band darker than 0.55x the 25-45 deg band
    b1 = (ELs > math.radians(2)) & (ELs < math.radians(20))
    b2 = (ELs > math.radians(25)) & (ELs < math.radians(45))
    thr = 0.55 * np.median(Ls[b2])
    st["horizon_dark_frac"] = float((Ls[b1] < thr).mean())
    return st, rgb


def preview(rgb, st, long_side=1024):
    h, w, _ = rgb.shape
    L = H.luminance(rgb)
    EL, AZ, wgt = H.grid(h, w)
    up = EL > 0
    k = 0.3 / max(st["Lup_cos"], 1e-6)
    img = H.to_srgb8(H.aces(rgb * k * 1.0))
    im = Image.fromarray(img)
    if w != long_side:
        im = im.resize((long_side, long_side // 2), Image.LANCZOS)
    return im


def caption(im, name, st):
    d = ImageDraw.Draw(im)
    t1 = "%s" % name
    t2 = "z/h %.2f  cct %d  patch az %+.0f el %.0f x%.2f  share %.2f  struct %.2f  dark %.2f" % (
        st["zen_hor_ratio"], st["cct_up"], st["patch_az_img"], st["patch_el"], st["patch_excess_over_bg"],
        st["patch_irradiance_share"], st["struct"], st["horizon_dark_frac"])
    d.rectangle([0, 0, im.width, 26], fill=(0, 0, 0))
    d.text((4, 2), t1, fill=(255, 255, 0))
    d.text((4, 13), t2, fill=(200, 255, 200))
    # horizon line + 20deg line
    hz = im.height // 2
    d.line([(0, hz), (im.width, hz)], fill=(255, 0, 0), width=1)
    return im


if __name__ == "__main__":
    out, label = sys.argv[1], sys.argv[2]
    files = sys.argv[3:]
    os.makedirs(out, exist_ok=True)
    allst = {}
    ims = []
    for p in files:
        name = os.path.basename(p).replace(".hdr", "")
        try:
            st, rgb = analyse(p)
        except Exception as e:  # noqa: BLE001
            print("FAIL", name, e)
            continue
        allst[name] = st
        im = caption(preview(rgb, st, 720), name, st)
        im.save(os.path.join(out, name + ".png"))
        ims.append(im)
        print("%-40s z/h %.2f cct %5d up_cos %.3f patch az %+7.1f el %5.1f x%.2f share %.2f struct %.2f dark %.2f" % (
            name, st["zen_hor_ratio"], st["cct_up"], st["Lup_cos"], st["patch_az_img"], st["patch_el"],
            st["patch_excess_over_bg"], st["patch_irradiance_share"], st["struct"], st["horizon_dark_frac"]))
        sys.stdout.flush()
    json.dump(allst, open(os.path.join(out, label + "_stats.json"), "w"), indent=1)
    # sheets of 2 cols x 5 rows at 720x360
    per = 8
    for s in range(0, len(ims), per):
        chunk = ims[s:s + per]
        cols = 2
        rows = (len(chunk) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 720, rows * 360), (20, 20, 20))
        for i, im in enumerate(chunk):
            sheet.paste(im, ((i % cols) * 720, (i // cols) * 360))
        sheet.save(os.path.join(out, "%s_sheet_%d.png" % (label, s // per + 1)))
