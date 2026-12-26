"""Build the game's sky HDRIs from downloaded Poly Haven photographs (all processing is documented in Incoming/sky_web/NOTES.md).

Usage (with -I):  python -I tools/sky_make.py day|dusk|dayb <out_prefix>
  day   -> <out_prefix>_4k.hdr, <out_prefix>_2k.hdr   : soft November overcast (source overcast_soil_2) + baked low treeline
  dayb  -> same, source farmland_overcast (more broken, brighter cloud structure)
  dusk  -> same, source aarfontein_dusk (overcast blue hour) with the same baked treeline as `day`
Orientation is BAKED so TimeOfDay needs no _Rotation:  Unity compass bearing B = 90 + image azimuth (image u=0.5 -> east).
Day:  veiled-sun glow where TimeOfDay puts the sun at 15:00 (bearing 237.7, elevation 12.8), the hour of most screenshots.
Dusk: sunset glow at bearing 268 (TimeOfDay sunset ~16.75 h), just below/at the horizon.
All results are normalised so the cosine-weighted mean radiance of the upper hemisphere (what a +Y facing white surface gets from the sky) is 1.0.
"""
import math
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sky_hdr as H  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = {
    "overcast_soil_2": os.path.join(ROOT, "Incoming", "sky_web", "best4k", "overcast_soil_2_4k", "overcast_soil_2_4k.hdr"),
    "farmland_overcast": os.path.join(ROOT, "Incoming", "sky_web", "best4k", "farmland_overcast_4k", "farmland_overcast_4k.hdr"),
    "aarfontein_dusk": os.path.join(ROOT, "Incoming", "sky_web", "best4k", "aarfontein_dusk_4k", "aarfontein_dusk_4k.hdr"),
}


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def blur(a, sigma_deg, w):
    """Gaussian blur on an equirect array (h,w[,c]) with wrap in x; sigma in degrees of azimuth (same px sigma in y)."""
    s = sigma_deg * w / 360.0
    if a.ndim == 2:
        return gaussian_filter(a, (s, s), mode=("nearest", "wrap"))
    return np.stack([gaussian_filter(a[..., c], (s, s), mode=("nearest", "wrap")) for c in range(a.shape[2])], -1)


def lum(rgb):
    return H.luminance(rgb)


def up_cos_mean(rgb, EL, wgt):
    L = lum(rgb)
    cw = np.where(EL > 0, np.sin(EL), 0) * wgt
    return float((L * cw).sum() / cw.sum())


def ang_dist(EL, AZ, el0, az0):
    c = np.sin(EL) * math.sin(el0) + np.cos(EL) * math.cos(el0) * np.cos(AZ - az0)
    return np.arccos(np.clip(c, -1, 1))


def roll_az(rgb, deg):
    return np.roll(rgb, int(round(deg / 360.0 * rgb.shape[1])), axis=1)


def wrap180(d):
    return (d + 180.0) % 360.0 - 180.0


def downsample2(rgb):
    h, w, c = rgb.shape
    return rgb.reshape(h // 2, 2, w // 2, 2, c).mean(axis=(1, 3))


def haze_colour(rgb, EL, w, el_lo=2.0, el_hi=7.0, sigma_az=18.0):
    """Per-azimuth horizon-band radiance (w,3), smoothed along azimuth."""
    el = np.degrees(EL[:, 0])
    rows = np.where((el > el_lo) & (el < el_hi))[0]
    band = rgb[rows].mean(axis=0)  # (w,3)
    s = sigma_az * w / 360.0
    return np.stack([gaussian_filter(band[:, c], s, mode="wrap") for c in range(3)], -1)


def ground_layer(EL, AZ, E, haze, near=(0.150, 0.138, 0.122), far=(0.092, 0.098, 0.078), seed=3, tint=(1, 1, 1)):
    """Plausible street-level ground radiance: wet tarmac / pavement / leaf litter near, grass & hedges far, hazed at the horizon."""
    h, w = EL.shape
    d = np.degrees(-EL)  # depression angle
    far_w = np.exp(-d / 9.0)  # 1 at the horizon -> 0 looking down
    near_c = np.array(near, np.float32)
    far_c = np.array(far, np.float32)
    alb = near_c[None, None, :] * (1 - far_w[..., None]) + far_c[None, None, :] * far_w[..., None]
    rng = np.random.default_rng(seed)
    n = rng.standard_normal((h // 8, w // 8)).astype(np.float32)
    n = gaussian_filter(n, 2.0, mode=("nearest", "wrap"))
    n /= n.std() + 1e-6
    n = np.kron(n, np.ones((8, 8), np.float32))[:h, :w]
    n = gaussian_filter(n, 6.0, mode=("nearest", "wrap"))
    alb = alb * (1 + 0.10 * n)[..., None]
    G = alb * E * np.array(tint, np.float32)[None, None, :]
    hz = (np.exp(-d / 1.6) * 0.65)[..., None]
    G = G * (1 - hz) + haze[None, :, :] * 0.55 * hz
    return G.astype(np.float32)


def treeline_matte(rgb, EL):
    """alpha of dark non-sky pixels (trees) in the 0..16 deg band, from luminance relative to the sky at that elevation."""
    L = lum(rgb)
    h, w = L.shape
    el = np.degrees(EL[:, 0])
    a = np.zeros_like(L)
    for r in np.where((el > -0.6) & (el < 18))[0]:
        ref = np.percentile(L[r], 75)
        a[r] = smoothstep(0.40, 0.13, L[r] / max(ref, 1e-6))
    fade = 1 - smoothstep(10.0, 17.0, el)
    a *= fade[:, None]
    return np.clip(a, 0, 1)


def add_glow(rgb, EL, AZ, el0_deg, bearing_deg, A_core, s_core, A_halo, s_halo, A_wide, s_wide, warm, soften):
    """Veiled sun / thin-cloud bright patch: multiplicative gain that also lowers local cloud contrast and warms slightly."""
    az0 = math.radians(bearing_deg - 90.0)
    th = np.degrees(ang_dist(EL, AZ, math.radians(el0_deg), az0))
    g_core = np.exp(-(th / s_core) ** 2)
    g_halo = np.exp(-(th / s_halo) ** 2)
    g_wide = np.exp(-(th / s_wide) ** 2)
    gain = 1 + A_core * g_core + A_halo * g_halo + A_wide * g_wide
    gain *= smoothstep(-0.5, 2.5, np.degrees(EL))  # nothing below the horizon
    h, w = EL.shape
    if soften > 0:
        sm = blur(rgb, 2.2, w)
        m = (soften * g_halo)[..., None]
        rgb = rgb * (1 - m) + sm * m
    tint = np.array(warm, np.float32)
    mix = np.clip(0.55 * g_halo + 0.35 * g_core, 0, 1)[..., None]
    rgb = rgb * gain[..., None] * (1 + (tint[None, None, :] - 1) * mix)
    return rgb


WRITE = True


def finish(rgb, EL, wgt, out_prefix, target=1.0):
    k = target / up_cos_mean(rgb, EL, wgt)
    rgb = (rgb * k).astype(np.float32)
    if WRITE:
        H.write_hdr(out_prefix + "_4k.hdr", rgb)
        H.write_hdr(out_prefix + "_2k.hdr", downsample2(rgb))
        print("wrote", out_prefix, "scale", k)
    return rgb


def quick_preview(rgb, png, k=0.30, bearings=(340, 20, 238, 150)):
    """Panorama strip (el -12..+62) on top, perspective views (75 deg fov, pitch +10, given compass bearings) below."""
    import sky_view as V
    from PIL import Image
    h, w, _ = rgb.shape
    strip = Image.fromarray(H.to_srgb8(H.aces(rgb[int(h * (0.5 - 62 / 180)):int(h * (0.5 + 12 / 180))] * k)))
    strip = strip.resize((1920, int(1920 * strip.height / strip.width)), Image.LANCZOS)
    views = [V.render(rgb, 75, 10, b - 90.0, k, 480, 300) for b in bearings]
    sheet = Image.new("RGB", (1920, strip.height + 300))
    sheet.paste(strip, (0, 0))
    for i, v in enumerate(views):
        sheet.paste(v, (480 * i, strip.height))
    sheet.save(png)


# ---------------------------------------------------------------------------------------------------------------------
def make_day(src_key, out_prefix, cfg):
    rgb = H.read_hdr(SRC[src_key])
    h, w, _ = rgb.shape
    EL, AZ, wgt = H.grid(h, w)
    el_deg = np.degrees(EL)
    # 0. roll so the source's brightest low-level break lands under the baked sun position
    L = lum(rgb)
    band = L[np.where((el_deg[:, 0] > 4) & (el_deg[:, 0] < 16))[0]].mean(axis=0)
    bs = gaussian_filter(band, 10 * w / 360.0, mode="wrap")
    az_src = (np.argmax(bs) + 0.5) / w * 360.0 - 180.0
    a_target = wrap180(cfg["sun_bearing"] - 90.0)
    roll = wrap180(a_target - az_src) + cfg.get("roll_extra", 0.0)
    rgb = roll_az(rgb, roll)
    print("source bright break az %.1f -> rolled by %.1f deg" % (az_src, roll))
    k0 = 1.0 / up_cos_mean(rgb, EL, wgt)
    rgb = rgb * k0
    matte = treeline_matte(rgb, EL)
    # 1. cloud contrast (log domain high-pass scaling) above the treeline
    if cfg.get("contrast", 1.0) != 1.0:
        Lc = lum(rgb)
        lg = np.log(np.maximum(Lc, 1e-4))
        low = gaussian_filter(lg, (3.0 * w / 360, 3.0 * w / 360), mode=("nearest", "wrap"))
        c = 1 + (cfg["contrast"] - 1) * smoothstep(4.0, 12.0, el_deg)
        rgb = rgb * np.exp((low + c * (lg - low)) - lg)[..., None]
    # 2. colour: cool grey-blue overcast
    rgb = rgb * np.array(cfg["wb"], np.float32)[None, None, :]
    sat = cfg.get("sat", 1.0)
    if sat != 1.0:
        Lm = lum(rgb)[..., None]
        rgb = Lm + (rgb - Lm) * sat
    # 3. horizon haze (damp November air): lifts and softens the horizon band and the treeline silhouettes
    hz = haze_colour(rgb, EL, w)
    hf = (cfg["haze"] * np.exp(-np.maximum(el_deg, 0) / cfg.get("haze_tau", 5.0)))[..., None] * (el_deg > -1)[..., None]
    rgb = rgb * (1 - hf) + hz[None, :, :] * hf
    # 4. veiled-sun glow
    rgb = add_glow(rgb, EL, AZ, cfg["sun_el"], cfg["sun_bearing"], cfg["A_core"], cfg["s_core"], cfg["A_halo"], cfg["s_halo"],
                   cfg["A_wide"], cfg["s_wide"], cfg["sun_warm"], cfg["soften"])
    # 5. ground
    E = up_cos_mean(rgb, EL, wgt)
    G = ground_layer(EL, AZ, E, hz, near=cfg["ground_near"], far=cfg["ground_far"])
    mg = smoothstep(-0.05, -0.55, el_deg)[..., None]
    mg = np.where(el_deg[..., None] < -0.05, mg, 0.0)
    rgb = rgb * (1 - mg) + G * mg
    return finish(rgb, EL, wgt, out_prefix), matte, roll, hz


def make_dusk(out_prefix, cfg, matte_day, hz_day, day_roll):
    rgb = H.read_hdr(SRC["aarfontein_dusk"])
    h, w, _ = rgb.shape
    EL, AZ, wgt = H.grid(h, w)
    el_deg = np.degrees(EL)
    L = lum(rgb)
    rows = np.where((el_deg[:, 0] > 2) & (el_deg[:, 0] < 10))[0]
    band = L[rows].mean(axis=0)
    bs = gaussian_filter(band, 8 * w / 360.0, mode="wrap")
    az_src = (np.argmax(bs) + 0.5) / w * 360.0 - 180.0
    a_target = wrap180(cfg["glow_bearing"] - 90.0)
    roll = wrap180(a_target - az_src)
    rgb = roll_az(rgb, roll)
    print("dusk source glow az %.1f -> rolled by %.1f" % (az_src, roll))
    rgb = rgb * (1.0 / up_cos_mean(rgb, EL, wgt))
    # remove the source's hills/scrub: replace el < e0 by the sky just above, continuing a gentle gradient toward the horizon
    e0 = cfg["inpaint_el"]
    r0 = int((0.5 - e0 / 180.0) * h)
    ref = rgb[r0 - 6:r0 + 6].mean(axis=0)  # (w,3)
    ref = np.stack([gaussian_filter(ref[:, c], 0.6 * w / 360.0, mode="wrap") for c in range(3)], -1)
    ramp = (1 + 0.20 * np.clip((e0 - el_deg) / e0, 0, 1.5))[..., None]
    fill = ref[None, :, :] * ramp
    mfill = (el_deg < e0)[..., None]
    wfill = smoothstep(e0, e0 - 1.2, el_deg)[..., None]
    rgb = np.where(mfill, rgb * (1 - wfill) + fill * wfill, rgb)
    # blue hour grade
    rgb = rgb * np.array(cfg["wb"], np.float32)[None, None, :]
    Lm = lum(rgb)[..., None]
    rgb = Lm + (rgb - Lm) * cfg["sat"]
    # sunset glow band under the cloud deck (dull salmon-orange) around the sunset bearing
    az0 = math.radians(cfg["glow_bearing"] - 90.0)
    daz = np.abs((AZ - az0 + np.pi) % (2 * np.pi) - np.pi)
    horiz = np.exp(-((el_deg - cfg["glow_el"]) / cfg["glow_sig_el"]) ** 2)
    glow = np.exp(-(np.degrees(daz) / cfg["glow_sig_az"]) ** 2) * horiz
    Lmean = float(lum(rgb)[el_deg > 20].mean())
    rgb = rgb + glow[..., None] * cfg["glow_amp"] * Lmean * np.array(cfg["glow_rgb"], np.float32)[None, None, :]
    # haze
    hz = haze_colour(rgb, EL, w, 2.0, 8.0)
    hf = (cfg["haze"] * np.exp(-np.maximum(el_deg, 0) / 6.0))[..., None] * (el_deg > -1)[..., None]
    rgb = rgb * (1 - hf) + hz[None, :, :] * hf
    # composite the same baked treeline as the day sky: near-black silhouettes against the dusk glow
    m = matte_day.astype(np.float32)[..., None]
    tree = (cfg["tree_k"] * np.maximum(hz, 1e-4))[None, :, :] * np.ones((h, 1, 3), np.float32)
    rgb = rgb * (1 - m) + tree * m
    E = up_cos_mean(rgb, EL, wgt)
    G = ground_layer(EL, AZ, E, hz, near=cfg["ground_near"], far=cfg["ground_far"], seed=9, tint=cfg["ground_tint"])
    mg = smoothstep(-0.05, -0.55, el_deg)[..., None]
    mg = np.where(el_deg[..., None] < -0.05, mg, 0.0)
    rgb = rgb * (1 - mg) + G * mg
    return finish(rgb, EL, wgt, out_prefix), hz


DAY_A = dict(
    sun_bearing=237.7, sun_el=12.8,                  # TimeOfDay at 15:00
    wb=(0.965, 1.0, 1.045), sat=0.92, contrast=0.92,
    haze=0.20, haze_tau=5.0,
    A_core=1.6, s_core=3.5, A_halo=0.9, s_halo=11.0, A_wide=0.35, s_wide=32.0,
    sun_warm=(1.04, 1.0, 0.90), soften=0.55,
    ground_near=(0.150, 0.138, 0.122), ground_far=(0.092, 0.098, 0.078),
)
DAY_B = dict(DAY_A, wb=(0.955, 0.995, 1.05), contrast=0.78, haze=0.26, A_core=1.8, A_halo=1.0)
DUSK = dict(
    glow_bearing=268.0, glow_el=1.5, glow_sig_el=5.0, glow_sig_az=34.0, glow_amp=2.4, glow_rgb=(1.00, 0.52, 0.28),
    wb=(0.52, 0.70, 1.0), sat=0.80, haze=0.22, inpaint_el=4.2, tree_k=0.05,
    ground_near=(0.11, 0.115, 0.13), ground_far=(0.07, 0.075, 0.09), ground_tint=(0.85, 0.9, 1.1),
)

if __name__ == "__main__":
    mode, out = sys.argv[1], sys.argv[2]
    if len(sys.argv) > 3 and sys.argv[3] == "dry":
        WRITE = False
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if mode == "day":
        (img, matte, roll, hz) = make_day("overcast_soil_2", out, DAY_A)
        quick_preview(img, out + "_preview.png")
    elif mode == "dayb":
        (img, matte, roll, hz) = make_day("farmland_overcast", out, DAY_B)
        quick_preview(img, out + "_preview.png")
    elif mode == "dusk":
        WRITE_SAVE = WRITE
        WRITE = False  # do not rewrite the day files
        _, matte, roll, hz = make_day("overcast_soil_2", out, DAY_A)
        WRITE = WRITE_SAVE
        img, hz2 = make_dusk(out, DUSK, matte, hz, roll)
        quick_preview(img, out + "_preview.png", k=0.30)
