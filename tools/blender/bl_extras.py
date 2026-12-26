"""Variation kit for the street: bins, bikes, pots, fences, railings, paving, dishes. Everything takes the bl_common.Scene S and a random.Random."""
import math, random
from mathutils import Vector

BIN_COLOURS = ['bin_green', 'bin_black', 'bin_blue']


def wheelie_bin(S, x, y, rot, mat='bin_green', lid_open=False):
    """Plastic wheelie bin with a slightly flared body, hinged lid, handle bar and two wheels."""
    S.push((x, y, 0), rot)
    S.box(mat, (0, 0, 0.5), (0.56, 0.7, 0.9), 0.03)
    S.box(mat, (0, 0.0, 0.96), (0.6, 0.76, 0.05), 0.02)
    S.box('bin_black', (0, -0.36, 0.99), (0.46, 0.05, 0.04), 0.01)
    S.box('bin_black', (0, 0.37, 0.52), (0.32, 0.02, 0.05), 0.005)
    for sx in (-1, 1):
        S.cylinder('bin_black', (sx * 0.3, 0.3, 0.1), 0.1, 0.05, 12, 1.0, axis='x')
    S.pop()


def bicycle(S, x, y, rot, rnd, frame='paint_green'):
    """A child's/adult bike leaning against the wall or lying on the lawn."""
    S.push((x, y, 0), rot)

    def wheel(cx):
        n = 14
        for i in range(n):
            a0, a1 = i * math.tau / n, (i + 1) * math.tau / n
            S.limb('iron_black', (0.0, cx + 0.33 * math.cos(a0), 0.34 + 0.33 * math.sin(a0)), (0.0, cx + 0.33 * math.cos(a1), 0.34 + 0.33 * math.sin(a1)), 0.016, 0.016, 5)
        for k in range(6):
            a = k * math.tau / 6
            S.limb('iron_black', (0.0, cx, 0.34), (0.0, cx + 0.33 * math.cos(a), 0.34 + 0.33 * math.sin(a)), 0.004, 0.004, 4)

    wheel(-0.5)
    wheel(0.5)
    S.limb(frame, (0, -0.5, 0.34), (0, -0.05, 0.62), 0.016, 0.016, 6)
    S.limb(frame, (0, -0.05, 0.62), (0, 0.38, 0.62), 0.016, 0.016, 6)
    S.limb(frame, (0, 0.38, 0.62), (0, 0.5, 0.34), 0.016, 0.016, 6)
    S.limb(frame, (0, -0.05, 0.62), (0, 0.02, 0.34), 0.016, 0.016, 6)
    S.limb('iron_black', (0, 0.38, 0.62), (0, 0.4, 0.84), 0.012, 0.012, 6)
    S.box('iron_black', (0, 0.4, 0.85), (0.5, 0.02, 0.02))
    S.box('iron_black', (0, -0.1, 0.68), (0.06, 0.2, 0.04), 0.01)
    S.pop()


def plant_pot(S, x, y, rnd, h=0.3):
    S.cylinder('terracotta', (x, y, 0), h * 0.5, h, 14, 1.25)
    S.cylinder('wx_soil_dark', (x, y, h - 0.01), h * 0.55, 0.02, 14)
    S.blob('foliage', (x, y, h + 0.1), h * 0.55, 1, 0.3, 0.7)
    fm = rnd.choice(('flower_red', 'flower_pink', 'flower_yellow', 'flower_white', 'flower_purple'))
    for _ in range(rnd.randint(3, 6)):
        S.blob(fm, (x + rnd.uniform(-0.1, 0.1), y + rnd.uniform(-0.1, 0.1), h + 0.18 + rnd.uniform(0, 0.06)), 0.03, 1, 0.1, 0.8)


def bird_bath(S, x, y):
    S.cylinder('stone_trim', (x, y, 0), 0.12, 0.08, 12, 1.2)
    S.cylinder('stone_trim', (x, y, 0.08), 0.07, 0.6, 10, 0.8)
    S.cylinder('stone_trim', (x, y, 0.66), 0.27, 0.09, 16, 1.5)


def picket_fence(S, x0, y0, x1, y1, rnd, h=0.95, mat='paint_white'):
    """White (or weathered) picket fence: boards lean, vary in height, a few missing; two rails; posts."""
    d = Vector((x1 - x0, y1 - y0, 0))
    L = d.length
    if L < 0.2:
        return
    ux = d.normalized()
    ang = math.degrees(math.atan2(d.y, d.x))
    n = int(L / 0.13)
    for i in range(n):
        if rnd.random() < 0.04:
            continue
        t = (i + 0.5) / n
        px, py = x0 + d.x * t, y0 + d.y * t
        hh = h + rnd.uniform(-0.03, 0.03)
        bm_ = mat if rnd.random() < 0.8 else 'fence_wood'
        S.box(bm_, (px, py, hh / 2 + 0.05), (0.075, 0.018, hh), 0.0, ang + rnd.uniform(-3, 3))
    S.decal_v('sign_decal_moss', (x0, y0), (x1, y1), 0.0, 0.3, 0.02, (0, 1))
    S.decal_v('sign_decal_moss', (x0, y0), (x1, y1), 0.0, 0.25, 0.02, (0, -1))
    S.decal_v('sign_decal_damp', (x0, y0), (x1, y1), 0.0, 0.7, 0.022, (0, 1))
    S.decal_v('sign_decal_damp', (x0, y0), (x1, y1), 0.0, 0.7, 0.022, (0, -1))
    for zz in (0.25, 0.7):
        S.box(mat, ((x0 + x1) / 2, (y0 + y1) / 2, zz), (L, 0.03, 0.045), 0.0, ang)
    for k in range(int(L / 2.0) + 2):
        t = min(1.0, k * 2.0 / L)
        S.box(mat, (x0 + d.x * t, y0 + d.y * t, 0.55), (0.09, 0.09, 1.1), 0.005, ang)


def iron_railing(S, x0, y0, x1, y1, rnd, h=0.9):
    d = Vector((x1 - x0, y1 - y0, 0))
    L = d.length
    if L < 0.2:
        return
    ang = math.degrees(math.atan2(d.y, d.x))
    n = int(L / 0.12)
    for i in range(n + 1):
        t = i / max(1, n)
        px, py = x0 + d.x * t, y0 + d.y * t
        S.limb('iron_black', (px, py, 0.05), (px, py, h + rnd.uniform(-0.01, 0.01)), 0.009, 0.007, 5)
        S.blob('iron_black', (px, py, h + 0.01), 0.014, 1, 0.0, 1.0)
    for zz in (0.18, h - 0.04):
        S.box('iron_black', ((x0 + x1) / 2, (y0 + y1) / 2, zz), (L, 0.02, 0.025), 0.0, ang)
    for k in range(int(L / 2.4) + 2):
        t = min(1.0, k * 2.4 / L)
        S.box('iron_black', (x0 + d.x * t, y0 + d.y * t, h / 2), (0.05, 0.05, h + 0.1), 0.004, ang)


def paving(S, cx, cy, sx, sy, kind, rnd):
    """Front-garden surface laid over the lawn: block paving (herringbone-ish colour variation) or gravel."""
    if kind == 'gravel':
        gm = rnd.choice(['wx_gravel_grey', 'wx_gravel_pebble', 'wx_gravel_dark', 'wx_gravel_pink'])
        S.box(gm, (cx, cy, 0.03), (sx, sy, 0.05), 0.02)
        for _ in range(int(sx * sy * 1)):
            S.blob('gravel_grey', (cx + rnd.uniform(-sx / 2, sx / 2), cy + rnd.uniform(-sy / 2, sy / 2), 0.055), 0.03, 0, 0.3, 0.5)
    else:
        S.box(rnd.choice(['wx_herringbone_red', 'wx_herringbone_grey', 'wx_herringbone_buff', 'wx_block_grey_interlock', 'wx_block_red', 'wx_block_old_brick', 'wx_block_mossy', 'wx_block_charcoal']), (cx, cy, 0.03), (sx, sy, 0.05), 0.0)


def satellite_dish(S, x, y, z, rnd):
    """Small white Sky dish on a bracket (1991 would have none, but it's the 'every house is different' detail the critics want)."""
    S.box('paint_white', (x, y + 0.12, z), (0.06, 0.24, 0.06))
    S.blob('paint_white', (x, y + 0.27, z + 0.02), 0.22, 1, 0.0, 0.2)
    S.limb('iron_black', (x, y + 0.27, z + 0.02), (x - 0.05, y + 0.52, z + 0.12), 0.01, 0.01, 5)


def rotary_dryer(S, x, y):
    S.limb('iron_black', (x, y, 0), (x, y, 1.7), 0.02, 0.02, 6)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        S.limb('iron_black', (x, y, 1.7), (x + 1.0 * math.cos(a), y + 1.0 * math.sin(a), 1.85), 0.008, 0.008, 4)
    for r in (0.5, 0.8):
        for k in range(8):
            a0, a1 = k * math.tau / 8, (k + 1) * math.tau / 8
            S.limb('plastic_white', (x + r * math.cos(a0), y + r * math.sin(a0), 1.8), (x + r * math.cos(a1), y + r * math.sin(a1), 1.8), 0.003, 0.003, 3)
