"""Varied British suburban houses. Local frame: origin at the middle of the front wall on the ground, front faces +y, body extends to -y."""
import math, random
from mathutils import Vector

T = 0.32
STOREY = 2.6
WALLS = ['wx_brick_red_facing', 'wx_brick_red_orange', 'wx_brick_brown_modern', 'wx_brick_mottled_red', 'wx_brick_dark_red_grime', 'wx_brick_mixed_pink',
         'wx_brick_pink_weathered', 'wx_brick_brown_engineering', 'wx_brick_victorian_multi', 'wx_brick_londonstock_grimy', 'wx_brick_cream_buff',
         'wx_brick_red_damp_mossy', 'wx_brick_dark_purple', 'wx_brick_painted_white', 'red_brick_03', 'bricks097']
WALL_W = [6, 6, 5, 5, 4, 3, 3, 3, 2, 2, 2, 2, 2, 1, 3, 2]
RENDERS = ['wx_render_beige', 'wx_render_cream_smooth', 'wx_render_grey_stained', 'wx_render_patched', 'wx_render_stained', 'wx_render_white_cracked',
           'wx_pebbledash_grey', 'wx_pebbledash_pale', 'wx_roughcast_beige', 'wx_roughcast_white', 'wx_stone_cladding_beige', 'wx_stone_cladding_olive']
ROOFS = ['wx_roof_interlock_brown', 'wx_roof_interlock_grey', 'wx_roof_interlock_moss', 'wx_roof_conc_grey', 'wx_roof_conc_grey_dirty', 'wx_roof_conc_grey_moss',
         'wx_roof_clay_plain', 'wx_roof_clay_lichen', 'wx_roof_slate', 'wx_roof_dark_moss']
ROOF_W = [5, 4, 3, 4, 4, 2, 3, 2, 3, 2]
TRIMS = ['wx_wood_painted_white', 'wx_wood_painted_white', 'wx_wood_painted_cream', 'paint_brown', 'paint_green', 'wx_wood_painted_peeling']
DOORS = ['door_blue', 'door_green', 'door_red', 'door_black', 'door_cream', 'door_brown']
CURTAINS = ['curtain_a', 'curtain_b', 'curtain_c', 'curtain_d']
WARM = (1.0, 0.78, 0.5)


def make_spec(rng, i, no4=False):
    """Random but plausible house description."""
    kind = rng.choices(['hip', 'gable_side', 'gable_front', 'bungalow', 'townhouse'], [4, 3, 3, 1.6, 0.0])[0]
    if no4:
        kind = 'hip'
    floors = {'bungalow': 1, 'townhouse': 3}.get(kind, 2)
    wall = rng.choices(WALLS, WALL_W)[0]
    sp = dict(
        kind=kind, floors=floors, wall=wall,
        render=(rng.choice(RENDERS) if floors == 2 and rng.random() < 0.32 else None),
        roof=rng.choices(ROOFS, ROOF_W)[0], trim=rng.choice(TRIMS), door_color=rng.choice(DOORS),
        W=rng.uniform(7.8, 9.4), D=rng.uniform(9.8, 11.5),
        pitch=rng.uniform(28, 40), door_x=rng.choice([-1, 1]) * rng.uniform(1.2, 1.9),
        bay=rng.random() < 0.4, porch=rng.random() < 0.35,
        garage=rng.choice(['flat', 'pitched', 'hip', 'gable_front', 'pitched', 'hip']), garage_side=rng.choice([-1, 1]), chimneys=rng.choice([1, 1, 2]),
        win_style=rng.choice(['sash', 'casement', 'casement', 'picture']),
        curtains=rng.random() < 0.7, setback=rng.uniform(-1.2, 1.5), shift=rng.uniform(-0.9, 0.9),
        lit=set(k for k in range(8) if rng.random() < 0.3), seed=rng.randrange(10 ** 6),
        cross=False, wing=None, dormer=False,
        door_style=rng.choice(['panel', 'panel', 'glazed', 'sunburst', 'planks', 'composite']),
        age=rng.choice([0.15, 0.4, 0.6, 0.8, 1.0, 1.0]), dish=rng.random() < 0.3)
    if kind == 'gable_front':
        sp['W'] = rng.uniform(7.8, 8.8)
    if kind == 'townhouse':
        sp.update(W=rng.uniform(5.8, 6.6), D=rng.uniform(9.5, 10.5), pitch=rng.uniform(24, 32), garage='flat', bay=False, wing=None)
    if kind in ('hip', 'gable_side') and floors == 2 and not no4:
        if rng.random() < 0.30:
            sp.update(cross=True, bay=False, porch=False)
        elif rng.random() < 0.22:
            sp['wing'] = 'one'
    if kind == 'bungalow':
        sp.update(dormer=False, W=rng.uniform(9.0, 11.0), D=rng.uniform(8.5, 10.0), wing=rng.choice([None, 'one']))
    if no4:   # Number 4: big, tidy, brick, garage, bay window, cream trim
        sp.update(W=9.4, D=11.5, wall='wx_brick_red_facing', render=None, roof='wx_roof_interlock_brown', trim='wx_wood_painted_cream', garage_side=1,
                  door_color='door_blue', door_x=-1.5, bay=True, porch=True, garage='pitched', chimneys=2,
                  win_style='sash', curtains=True, lit={0, 1, 3}, setback=0, shift=0)
    return sp


# ---------------------------------------------------------------------------------------------------- parts
def weather_wall(S, a, b, out, z0=0.15, off=0.012, moss_h=0.95, top=None, age=1.0):
    """Rising damp, green algae and moss clumps along the base of a wall face (a->b, local coords, out = outward direction)."""
    if age < 0.25:                                                                     # freshly repainted: only a little damp at the base
        S.decal_v('sign_decal_damp', a, b, z0, z0 + 0.4, off, out)
        return
    S.decal_v('sign_decal_damp', a, b, z0, z0 + 0.7 + 0.65 * age, off, out)
    moss_h = moss_h * (0.45 + 0.55 * age)
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(L / 1.3))
    for i in range(n):
        if random.random() < 0.95:
            t0, t1 = (i + random.uniform(0, 0.3)) / n, (i + random.uniform(0.65, 1.0)) / n
            p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            S.decal_v('sign_decal_moss', p0, p1, z0, z0 + random.uniform(0.25, moss_h), off + 0.004, out)


def roof_moss(S, A, B, C, D, patches=4):
    """Moss and lichen patches on a roof slope (A,B eave corners, D,C ridge corners)."""
    A, B, C, D = (Vector(p) for p in (A, B, C, D))
    nrm = (B - A).cross(D - A)
    if nrm.z < 0:
        nrm = -nrm
    nrm = nrm.normalized() * 0.014
    pt = lambda s, t: A + (B - A) * s + (D - A) * t
    for _ in range(patches):
        w = random.uniform(0.07, 0.22)
        s0 = random.uniform(0.02, 0.9 - w)
        t0 = random.uniform(0.0, 0.5)
        t1 = t0 + random.uniform(0.12, 0.3)
        mat = 'sign_decal_patch' if random.random() < 0.7 else 'sign_decal_lichen'
        quad = [pt(s0 + w, t0), pt(s0, t0), pt(s0, t1), pt(s0 + w, t1)]
        S.poly(mat, [tuple(q + nrm) for q in quad])


def window(S, cx, cz, w, h, style, trim, lit, curtain=None, light=False, lintel='stone_trim'):
    f = 0.065
    yf = -0.16
    S.box(trim, (cx, yf, cz + h / 2 - f / 2), (w, 0.10, f), 0.008)
    S.box(trim, (cx, yf, cz - h / 2 + f / 2), (w, 0.10, f), 0.008)
    S.box(trim, (cx - w / 2 + f / 2, yf, cz), (f, 0.10, h), 0.008)
    S.box(trim, (cx + w / 2 - f / 2, yf, cz), (f, 0.10, h), 0.008)
    iw, ih = w - 2 * f, h - 2 * f
    if style == 'sash':
        S.box(trim, (cx, yf, cz), (0.035, 0.08, ih), 0.004)
        S.box(trim, (cx, yf, cz + 0.02), (iw, 0.08, 0.035), 0.004)
        if w > 1.3:
            S.box(trim, (cx - iw / 4, yf, cz + 0.02), (0.025, 0.07, ih), 0.003)
            S.box(trim, (cx + iw / 4, yf, cz + 0.02), (0.025, 0.07, ih), 0.003)
    elif style == 'casement':
        S.box(trim, (cx + iw * 0.15, yf, cz), (0.045, 0.08, ih), 0.004)
        S.box(trim, (cx + iw * 0.15 + iw * 0.17, yf, cz + ih * 0.2), (iw * 0.34, 0.08, 0.04), 0.004)
    if not lit:                                                                           # a dark room behind the glass gives the window depth
        S.box('interior_dark', (cx, yf + 0.20, cz), (iw, 0.02, ih))
    S.box('glass_lit' if lit else 'glass', (cx, yf - 0.03, cz), (iw, 0.02, ih))
    S.box('net_lit' if lit else 'net_white', (cx, yf - 0.046, cz + ih * 0.05), (iw * 0.96, 0.01, ih * 0.82))     # net curtains
    if curtain:
        S.box(curtain, (cx - iw * 0.3, yf - 0.065, cz + ih * 0.03), (iw * 0.4, 0.025, ih * 0.9))
        S.box(curtain, (cx + iw * 0.3, yf - 0.065, cz + ih * 0.03), (iw * 0.4, 0.025, ih * 0.9))
    if cz - h / 2 > 0.7:                                                                  # rain streaks running down from the sill
        S.decal_v('sign_decal_grime', (cx - w * 0.5 - 0.02, 0.0), (cx + w * 0.5 + 0.02, 0.0), max(0.16, cz - h / 2 - 1.3), cz - h / 2 - 0.09, 0.011, (0, 1))
    S.box('stone_trim', (cx, 0.04, cz - h / 2 - 0.04), (w + 0.2, 0.26, 0.08), 0.01)
    S.box(lintel, (cx, 0.0, cz + h / 2 + 0.07), (w + 0.28, 0.14, 0.14), 0.01)
    if lit and light:
        S.light((cx, -0.7, cz), WARM, 2.2, 6.5, 'point')


def door(S, cx, color, trim, number=False, style='panel'):
    S.box('stone_trim', (cx, 0.0, 2.16), (1.28, 0.14, 0.14), 0.01)
    S.box(trim, (cx - 0.5, -0.12, 1.05), (0.08, 0.12, 2.1), 0.008)
    S.box(trim, (cx + 0.5, -0.12, 1.05), (0.08, 0.12, 2.1), 0.008)
    color = {'door_green': 'wx_door_green_worn', 'door_blue': 'wx_door_navy_worn'}.get(color, color)
    S.box(color, (cx, -0.16, 1.02), (0.92, 0.07, 2.0), 0.012)
    for i in range(2):
        S.box(color, (cx, -0.11, 0.55 + i * 0.95), (0.62, 0.03, 0.62 if i == 0 else 0.5), 0.01)
    if style == 'glazed':
        S.box('glass_lit', (cx, -0.12, 1.55), (0.4, 0.02, 0.7))
        for k in (-1, 0, 1):
            S.box(color, (cx + k * 0.13, -0.115, 1.55), (0.02, 0.02, 0.7))
    elif style == 'sunburst':
        for k in range(5):
            S.box('glass_lit', (cx + (k - 2) * 0.09, -0.12, 1.86 + 0.05 * (1 - abs(k - 2) / 2.0)), (0.07, 0.02, 0.2 - 0.04 * abs(k - 2)))
    elif style == 'planks':
        for k in range(6):
            S.box('trim_dark', (cx - 0.4 + k * 0.16, -0.113, 1.02), (0.012, 0.012, 1.98))
        S.box('glass_lit', (cx, -0.12, 1.9), (0.36, 0.02, 0.1))
    elif style == 'composite':
        S.box('glass_lit', (cx - 0.22, -0.12, 1.5), (0.12, 0.02, 0.38))
        S.box('glass_lit', (cx + 0.22, -0.12, 1.5), (0.12, 0.02, 0.38))
        S.box('brass', (cx, -0.11, 1.12), (0.5, 0.02, 0.03))
    else:
        S.box('glass_lit', (cx, -0.12, 1.88), (0.5, 0.02, 0.18))
    S.box('brass', (cx, -0.10, 1.2), (0.12, 0.03, 0.05))
    S.box('brass', (cx + 0.32, -0.10, 1.05), (0.05, 0.05, 0.05))
    if number:
        S.box('sign_number4', (cx + 0.74, -0.005, 1.55), (0.24, 0.02, 0.24))        # the brass 4 on Number 4
    else:
        S.box('plate_white', (cx + 0.7, 0.0, 1.55), (0.12, 0.02, 0.09))
    S.box('doormat', (cx, 0.52, 0.165), (0.72, 0.46, 0.025), 0.005)
    S.box('concrete_pavement', (cx, 0.32, 0.075), (1.5, 0.55, 0.15), 0.01)


def roof_gable(S, W, D, H, y0, ov, pitch, mat, gable_mat, ridge_cap=True):
    """Ridge along x. Eaves at front (y=y0+ov) and back; gable triangles at x=+-W/2."""
    xr = W / 2 + 0.12
    yf, yb = y0 + ov, y0 - D - ov
    ym = y0 - D / 2
    Hr = H + (D / 2 + ov) * math.tan(math.radians(pitch))
    Hg = H + (D / 2) * math.tan(math.radians(pitch))
    A, B, Cc, Dd = (-xr, yf, H), (xr, yf, H), (xr, ym, Hr), (-xr, ym, Hr)
    A2, B2, C2, D2 = (-xr, yb, H), (xr, yb, H), (xr, ym, Hr), (-xr, ym, Hr)
    S.poly(mat, [B, A, Dd, Cc])
    S.poly(mat, [A2, B2, C2, D2])
    w = W / 2
    roof_moss(S, A, B, Cc, Dd, 9)
    roof_moss(S, A2, B2, C2, D2, 7)
    S.poly(gable_mat, [(-w, y0, H), (-w, y0 - D, H), (-w, ym, Hg)])
    S.poly(gable_mat, [(w, y0 - D, H), (w, y0, H), (w, ym, Hg)])
    S.poly('paint_cream', [A, B, B2, A2])                                  # soffit
    S.quad_strip('paint_cream', [A, B, B2, A2], [(p[0], p[1], p[2] - 0.15) for p in (A, B, B2, A2)])
    if ridge_cap:
        S.box('roof_ridge', (0, ym, Hr + 0.03), (W + 0.3, 0.16, 0.1), 0.01)
    return Hr - H


def roof_hip(S, W, D, H, ov, pitch, mat):
    xh = W / 2 + ov
    yf, yb = ov, -D - ov
    rise = xh * math.tan(math.radians(pitch))
    E0, E1, E2, E3 = (-xh, yf, H), (xh, yf, H), (xh, yb, H), (-xh, yb, H)
    Rf, Rb = (0, yf - xh, H + rise), (0, yb + xh, H + rise)
    if Rf[1] <= Rb[1]:
        Rf = Rb = (0, (yf + yb) / 2, H + (yf - yb) / 2 * math.tan(math.radians(pitch)))
    S.poly(mat, [E1, E0, Rf])
    S.poly(mat, [E2, E1, Rf, Rb] if Rf != Rb else [E2, E1, Rf])
    S.poly(mat, [E3, E2, Rb])
    S.poly(mat, [E0, E3, Rb, Rf] if Rf != Rb else [E0, E3, Rb])
    S.poly('paint_cream', [E0, E1, E2, E3])
    S.quad_strip('paint_cream', [E0, E1, E2, E3], [(p[0], p[1], p[2] - 0.16) for p in (E0, E1, E2, E3)])
    if Rf != Rb:
        S.box('roof_ridge', (0, (Rf[1] + Rb[1]) / 2, Rf[2] + 0.03), (0.16, Rf[1] - Rb[1], 0.1), 0.01)
    return Rf[2] - H


def chimney(S, x, y, base_z, top_z, brick):
    S.box(brick, (x, y, (base_z + top_z) / 2), (0.7, 0.55, top_z - base_z + 0.2), 0.01)
    S.box('concrete_pavement', (x, y, top_z + 0.14), (0.8, 0.65, 0.1), 0.01)
    for dx in (-0.17, 0.17):
        S.cylinder('chimney_pot', (x + dx, y, top_z + 0.19), 0.1, 0.4, 10, 0.85)


def porch(S, door_x, roof_mat, trim, wall):
    for sx in (-0.78, 0.78):
        S.box(trim, (door_x + sx, 1.0, 1.25), (0.1, 0.1, 2.5), 0.01)
    S.box('concrete_pavement', (door_x, 0.7, 0.07), (1.9, 1.3, 0.14), 0.01)
    S.push((door_x, 0, 0))
    roof_gable(S, 1.9, 1.2, 2.5, 1.35, 0.1, 38, roof_mat, trim, ridge_cap=False)
    S.pop()


def bay(S, bx, trim, wall, light=False, lit=False, curtain=None):
    S.box(wall, (bx, 0.3, 0.5), (2.5, 0.6, 1.0), 0.01)
    S.push((bx, 0.6, 0))
    window(S, 0, 1.55, 2.2, 1.2, 'sash', trim, lit, curtain, light)
    S.pop()
    for sx in (-1, 1):
        S.push((bx + sx * 1.25, 0.3, 0), -90 * sx)
        window(S, 0, 1.55, 0.5, 1.2, 'sash', trim, lit, curtain)
        S.pop()
    S.box('roof_ridge', (bx, 0.3, 2.3), (2.8, 0.9, 0.12), 0.02)


def garage(S, W, kind, wall, roof_mat, trim, front_len, side=1, rng=None, no4=False):
    """Attached garage on the +x (side=1) or -x (side=-1) flank. Varies in depth, front recess, roof shape and door."""
    rng = rng or random.Random(1)
    gw, gd, gh = 3.4, rng.uniform(5.0, 6.6), rng.uniform(2.4, 2.6)
    rec = rng.choice([0.0, 0.0, -0.9])                   # how far the garage front is set back from the house front
    xc = side * (W / 2 + gw / 2)
    lo, hi = sorted((side * W / 2, side * (W / 2 + gw)))
    door_mat = 'wx_metal_garage_white' if no4 else rng.choice(['wx_metal_garage_white', 'wx_metal_garage_grime', 'wx_wood_painted_cream', 'door_brown', 'door_green', 'door_blue'])
    S.wall(wall, lo, hi, rec - 0.2, 0.0, gh, 0.4, [(xc - 1.25, xc + 1.25, 0.0, 2.1)], 'x', 0.01)
    S.box(wall, (side * (W / 2 + gw - 0.2), rec - gd / 2, gh / 2), (0.4, gd, gh), 0.01)
    S.box(wall, (xc, rec - gd + 0.2, gh / 2), (gw, 0.4, gh), 0.01)
    S.box(door_mat, (xc, rec - 0.14, 1.04), (2.5, 0.06, 2.08), 0.01)
    if door_mat in ('wx_metal_garage_white', 'wx_metal_garage_grime', 'wx_wood_painted_cream'):          # up-and-over door: raised panels in 2 rows of 4
        for k in range(1, 4):
            S.box('iron_black', (xc, rec - 0.10, k * 0.52), (2.5, 0.02, 0.025))
        if no4:
            for r in range(4):
                for c in range(4):
                    S.box(door_mat, (xc - 0.93 + c * 0.62, rec - 0.11, 0.26 + r * 0.52), (0.5, 0.02, 0.4), 0.006)
            S.box('brass', (xc, rec - 0.12, 0.95), (0.18, 0.03, 0.05), 0.005)
    else:                                                   # wooden double doors
        S.box('iron_black', (xc, rec - 0.10, 1.04), (0.03, 0.02, 2.08))
        for dx in (-0.9, 0.9):
            S.box('iron_black', (xc + dx, rec - 0.10, 1.2), (0.12, 0.02, 0.04))
    if kind == 'hip':
        S.push((xc, rec, 0))
        roof_hip(S, gw, gd, gh, 0.3, 22.0, roof_mat)
        S.pop()
    elif kind == 'gable_front':
        S.push((xc, rec - gd / 2, 0), 90)
        roof_gable(S, gd, gw, gh, gw / 2, 0.25, 28.0, roof_mat, wall)
        S.pop()
    elif kind == 'pitched':
        S.push((xc, rec, 0))
        roof_gable(S, gw, gd, gh, 0.0, 0.3, 24.0, roof_mat, wall)
        S.pop()
    else:
        S.box('roof_ridge', (xc, rec - gd / 2, gh + 0.06), (gw + 0.3, gd + 0.3, 0.12), 0.02)
    ylen = front_len + 2.6 - rec
    S.box('concrete_pavement', (xc, rec + ylen / 2, 0.02), (gw - 0.3, ylen, 0.04))      # driveway across the front garden


# ---------------------------------------------------------------------------------------------------- the house


def no4_details(S, sp, W, D, top, dx, bx, upper, rng):
    """Everything that makes Number 4 the Dursleys' immaculate house: arches and keystones, sill brackets, panelled door with fanlight,
    knocker, letterbox, lantern, hanging basket, boot scraper, alarm box, air bricks, meter box, TV aerial, flaunching, fascia and ridge detail."""
    brick = sp['wall']
    # --- upper windows: soldier-course brick arch, keystone, sill brackets
    for o in upper:
        cx = (o[0] + o[1]) / 2
        zt, zb = o[3], o[2]
        S.box(brick, (cx, 0.01, zt + 0.17), (o[1] - o[0] + 0.5, 0.10, 0.22), 0.008)        # flat brick arch above the window
        S.box('stone_trim', (cx, 0.04, zt + 0.17), (0.2, 0.08, 0.26), 0.01)               # keystone
        for sx in (-1, 1):
            S.box('stone_trim', (cx + sx * (o[1] - o[0]) * 0.40, 0.08, zb - 0.16), (0.07, 0.08, 0.12), 0.01)   # sill brackets
    # --- ground floor bay: lead roof ribs and corbels
    if bx is not None:
        for k in (-1.0, -0.33, 0.33, 1.0):
            S.box('lead_grey', (bx + k * 1.0, 0.75, 2.26), (0.05, 0.08, 0.05))
        for k in (-1, 1):
            S.box('stone_trim', (bx + k * 1.2, 0.62, 2.18), (0.18, 0.16, 0.12), 0.01)
    # --- front door: panels already; add fanlight bars, knocker, letterbox, bell, lantern, mat, step, numbers, hanging basket
    S.box('glass_net', (dx, -0.13, 2.02), (0.62, 0.02, 0.2))
    for k in (-0.2, 0.0, 0.2):
        S.box('paint_white', (dx + k, -0.12, 2.02), (0.02, 0.03, 0.2))
    S.cylinder('brass', (dx, -0.08, 1.52), 0.045, 0.02, 12, axis='y')                    # knocker ring
    S.box('brass', (dx, -0.09, 1.34), (0.26, 0.025, 0.07), 0.005)                         # letterbox
    S.box('brass', (dx + 0.62, -0.06, 1.2), (0.05, 0.025, 0.08), 0.005)                  # doorbell plate
    S.box('iron_black', (dx - 0.72, 0.0, 1.95), (0.14, 0.14, 0.24), 0.01)                # porch lantern
    S.box('lamp_glow', (dx - 0.72, 0.0, 1.95), (0.09, 0.09, 0.16))
    S.light((dx - 0.72, 0.4, 1.9), (1.0, 0.8, 0.5), 3.0, 4.5, 'point')
    S.box('iron_black', (dx + 1.0, 0.25, 0.14), (0.3, 0.05, 0.28), 0.01)                  # boot scraper
    for k in range(5):                                                                    # hanging basket on the porch post
        S.blob(rng.choice(('flower_pink', 'flower_purple', 'flower_white')), (dx + 0.82 + rng.uniform(-0.11, 0.11), 1.0 + rng.uniform(-0.09, 0.09), 1.8 + rng.uniform(0, 0.05)), 0.03, 1, 0.15, 0.8)
        S.blob('foliage', (dx + 0.82 + rng.uniform(-0.1, 0.1), 1.0 + rng.uniform(-0.08, 0.08), 1.77), 0.055, 1, 0.3, 0.6)
    S.cylinder('iron_black', (dx + 0.82, 1.0, 1.7), 0.14, 0.12, 12, 0.7)
    # --- walls: air bricks, meter box, alarm box, downpipe brackets, outside tap
    for k in range(5):
        S.box('airbrick', (-W / 2 + 0.9 + k * 1.25 if k != 2 else -W / 2 + 0.9 + k * 1.25 + 0.0, 0.0, 0.32), (0.22, 0.03, 0.08))
    S.box('meter_box', (-W / 2 + 0.5, 0.0, 0.55), (0.45, 0.06, 0.4), 0.01)
    S.box('alarm_box', (W / 2 - 1.5, 0.05, top - 0.55), (0.28, 0.1, 0.16), 0.01)         # a 1991 bell-box burglar alarm
    S.box('alarm_blue', (W / 2 - 1.5, 0.11, top - 0.55), (0.16, 0.02, 0.07))
    S.cylinder('brass', (W / 2 - 0.2, 0.05, 0.65), 0.02, 0.1, 8, axis='y')               # outside tap
    # --- roof: chimney flaunching, aerial, fascia boards, verge detail
    ch_x = -W * 0.3 if W else 0
    S.limb('aerial', (W * 0.3, -D / 2, top + 2.6), (W * 0.3, -D / 2, top + 4.2), 0.025, 0.02, 6)
    for k in range(4):
        S.box('aerial', (W * 0.3, -D / 2, top + 3.0 + k * 0.32), (0.9 - k * 0.12, 0.02, 0.02))
    S.box('paint_cream', (0, 0.43, top + 0.0), (W + 0.9, 0.04, 0.2), 0.005)              # fascia face
    # --- gutter brackets
    for k in range(7):
        S.box('iron_black', (-W / 2 - 0.2 + k * (W + 0.4) / 6, 0.43, top - 0.27), (0.03, 0.12, 0.06))


def house(S, sp, front_len, lights=False):
    rng = random.Random(sp['seed'])
    W, D, floors = sp['W'], sp['D'], sp['floors']
    wall, trim = sp['wall'], sp['trim']
    Hg = STOREY                      # ground storey height
    top = STOREY * floors
    dx = sp['door_x']
    # slab / floors
    S.box('concrete_pavement', (0, -D / 2, 0.075), (W + 0.4, D + 0.4, 0.15), 0.01)
    S.box('wood_planks_dirt', (0, -D / 2, 0.19), (W - 2 * T, D - 2 * T, 0.1))
    for fl in range(1, floors):
        S.box('wood_planks_dirt', (0, -D / 2, fl * Hg + 0.12), (W - 2 * T, D - 2 * T, 0.2))
    S.box('white_plaster_02', (0, -D / 2, top - 0.05), (W - 2 * T, D - 2 * T, 0.1))

    # --- front openings
    gdir = -1 if dx > 0 else 1                      # side of the ground-floor window(s) relative to the door
    ground, upper = [(dx - 0.5, dx + 0.5, 0.0, 2.1)], []
    bx = None
    if sp['bay']:
        bx = gdir * W * 0.26
        ground.append((bx - 1.15, bx + 1.15, 0.15, 2.15))
    else:
        wx = gdir * W * 0.27
        ground.append((wx - 0.8, wx + 0.8, 0.85, 2.15))
    for fl in range(1, floors):
        n = 3 if W > 7.8 else (1 if W < 6.0 else 2)
        for k in range(n):
            ux = (-W / 2 + (k + 0.5) * W / n) * 0.82
            upper.append((ux - 0.58, ux + 0.58, fl * Hg + 0.85, fl * Hg + 2.15))

    def clip(ops, lo, hi):
        return [o for o in ops if o[2] >= lo - 1e-3 and o[3] <= hi + 1e-3]

    if sp['render'] and floors >= 2:
        S.wall(wall, -W / 2, W / 2, -T / 2, 0, Hg, T, clip(ground, 0, Hg), 'x', 0.01)
        S.wall(sp['render'], -W / 2, W / 2, -T / 2, Hg, top, T, clip(upper, Hg, top), 'x', 0.01)
        S.box('stone_trim', (0, 0.02, Hg + 0.05), (W + 0.12, 0.14, 0.1), 0.01)
    else:
        S.wall(wall, -W / 2, W / 2, -T / 2, 0, top, T, ground + upper, 'x', 0.01)
        for fl in range(1, floors):
            S.box('stone_trim', (0, 0.02, fl * Hg + 0.05), (W + 0.12, 0.14, 0.1), 0.01)
    # back and sides
    back_ops = [(-1.2, 0.0, 0.9, 2.1)]
    for fl in range(1, floors):
        back_ops += [(-2.0, -1.0, fl * Hg + 0.85, fl * Hg + 2.15), (0.6, 1.8, fl * Hg + 0.85, fl * Hg + 2.15)]
    if floors == 1:
        back_ops.append((0.8, 2.0, 0.85, 2.0))
    S.wall(wall, -W / 2, W / 2, -D + T / 2, 0, top, T, back_ops, 'x', 0.01)
    age_ = sp.get('age', 1.0)
    weather_wall(S, (-W / 2, 0.0), (W / 2, 0.0), (0, 1), top=top, age=age_)
    weather_wall(S, (-W / 2, -D), (W / 2, -D), (0, -1), top=top, age=age_)
    for sx_ in (-1, 1):
        weather_wall(S, (sx_ * W / 2, -D), (sx_ * W / 2, 0.0), (sx_, 0), top=top, age=age_)
    for sx in (-1, 1):
        S.wall(wall, -D + T, -T, sx * (W / 2 - T / 2), 0, top, T,
               ([(-D / 2 - 0.5, -D / 2 + 0.5, fl * Hg + 0.85, fl * Hg + 2.15) for fl in range(1, floors)] if sx > 0 else []), 'y', 0.01)

    # --- windows (front), door, bay, porch
    curtain = lambda k: rng.choice(CURTAINS) if sp['curtains'] and rng.random() < 0.8 else None
    style = sp['win_style']
    door(S, dx, sp['door_color'], trim, bool(sp.get('no4')), sp.get('door_style', 'panel') if not sp.get('no4') else 'panel')
    if sp['bay']:
        bay(S, bx, trim, wall, lights, 0 in sp['lit'], curtain(0))
    else:
        o = ground[1]
        window(S, (o[0] + o[1]) / 2, (o[2] + o[3]) / 2, o[1] - o[0], o[3] - o[2], style, trim, 0 in sp['lit'], curtain(0), lights)
    for k, o in enumerate(upper):
        window(S, (o[0] + o[1]) / 2, (o[2] + o[3]) / 2, o[1] - o[0], o[3] - o[2], style, trim, (k + 1) in sp['lit'], curtain(k), lights)
    if sp['porch']:
        porch(S, dx, sp['roof'], trim, wall)
    if sp.get('no4'):
        no4_details(S, sp, W, D, top, dx, bx, upper, rng)
    S.push((0, -D, 0), 180)
    window(S, 0.0, 1.5, 1.2, 1.2, 'casement', trim, False)
    for fl in range(1, floors):
        window(S, 0.0, fl * Hg + 1.5, 1.15, 1.3, 'casement', trim, False)
        window(S, -1.5, fl * Hg + 1.5, 1.15, 1.3, 'casement', trim, False)
    S.pop()
    if floors >= 2:
        S.push((W / 2, -D / 2, 0), 270)
        for fl in range(1, floors):
            window(S, 0.0, fl * Hg + 1.5, 1.0, 1.3, 'casement', trim, False)
        S.pop()

    # --- roof
    kind = sp['kind']
    ov = 0.4
    if kind in ('hip', 'bungalow', 'townhouse'):
        rise = roof_hip(S, W, D, top, ov, sp['pitch'], sp['roof'])
    elif kind == 'gable_side':
        rise = roof_gable(S, W, D, top, 0.0, ov, sp['pitch'], sp['roof'], wall)
    else:   # gable_front: ridge along y; build the same roof in a frame rotated 90 degrees
        S.push((0, -D / 2, 0), 90)
        rise = roof_gable(S, D, W, top, W / 2, ov, sp['pitch'], sp['roof'], wall)
        S.pop()
    if sp.get('dish') and floors >= 2 and not sp.get('no4'):
        import bl_extras
        bl_extras.satellite_dish(S, (W * 0.5 - 0.5) * (1 if dx < 0 else -1), 0.0, top - 0.6, rng)
    # TV aerial on the ridge
    ax_ = 0.0 if kind != 'gable_side' else rng.choice([-1, 1]) * W * 0.22
    ay_ = -D / 2
    az_ = top + rise
    S.limb('iron_black', (ax_, ay_, az_), (ax_, ay_, az_ + 1.5), 0.02, 0.014, 6)
    S.box('iron_black', (ax_, ay_, az_ + 1.42), (0.9, 0.014, 0.014))                       # boom
    for i_ in range(5):
        S.box('iron_black', (ax_ - 0.4 + i_ * 0.2, ay_, az_ + 1.42), (0.012, 0.5 - i_ * 0.06, 0.012))   # elements
    # chimneys
    cx = rng.choice([-1, 1]) * W * 0.3
    for c in range(sp['chimneys']):
        chimney(S, cx - c * 2.2 * (1 if cx > 0 else -1), -D / 2 - (0.5 if c else 0), top + 0.2, top + rise * 0.85 + 0.6, wall if wall in WALLS else 'red_brick_03')
    # gutter + downpipe
    S.box('iron_black', (0, 0.43, top - 0.22), (W + 0.7, 0.1, 0.1), 0.01) if kind != 'gable_front' else None
    S.box('iron_black', (-W / 2 - 0.3 if dx > 0 else W / 2 + 0.3, 0.38, top / 2 - 0.1), (0.08, 0.08, top - 0.4))
    tanp = math.tan(math.radians(sp['pitch']))
    side = 1 if dx < 0 else -1               # the side opposite the door
    if sp.get('cross') and floors >= 2:
        Wp, Lp = 3.0, 1.1
        cgx = side * W * 0.22
        ops = [(cgx - 0.8, cgx + 0.8, 0.85, 2.15)] + [(cgx - 0.58, cgx + 0.58, fl * Hg + 0.85, fl * Hg + 2.15) for fl in range(1, floors)]
        S.wall(wall, cgx - Wp / 2, cgx + Wp / 2, Lp - T / 2, 0, top, T, ops, 'x', 0.01)
        for sx in (-1, 1):
            S.wall(wall, 0, Lp - T, cgx + sx * (Wp / 2 - T / 2), 0, top, T, [], 'y', 0.01)
        S.push((cgx, 0, 0))
        S.push((0, Lp, 0))
        for k, o in enumerate(ops):
            window(S, 0.0, (o[2] + o[3]) / 2, o[1] - o[0], o[3] - o[2], style, trim, k in sp['lit'], curtain(k), lights)
        S.pop()
        S.pop()
        S.push((cgx, -0.55 + 0.0, 0), 90)
        roof_gable(S, 3.3, Wp, top, Wp / 2, 0.25, sp['pitch'], sp['roof'], wall, ridge_cap=False)
        S.pop()
    if sp.get('wing'):
        ww, wd = 3.0, max(4.0, D - 2.5)
        wside = -sp.get('garage_side', 1)
        wx = wside * (W / 2 + ww / 2)
        hh = Hg
        S.wall(wall, wx - ww / 2, wx + ww / 2, -T / 2, 0, hh, T, [(wx - 0.8, wx + 0.8, 0.85, 2.15)], 'x', 0.01)
        S.wall(wall, -wd, -T, wx + wside * (ww / 2 - T / 2), 0, hh, T, [(-wd / 2 - 0.5, -wd / 2 + 0.5, 0.85, 2.0)], 'y', 0.01)
        S.wall(wall, wx - ww / 2, wx + ww / 2, -wd + T / 2, 0, hh, T, [], 'x', 0.01)
        S.push((wx, 0, 0))
        window(S, 0.0, 1.5, 1.6, 1.3, style, trim, 2 in sp['lit'], curtain(9), lights)
        roof_hip(S, ww, wd, hh, 0.3, 24.0, sp['roof'])
        S.pop()
    if sp.get('dormer') and kind in ('hip', 'gable_side', 'bungalow'):
        dxm = side * W * 0.2
        yd = -0.7
        zb = top + (0.4 - yd) * tanp
        dh = 1.25
        S.box(trim, (dxm, yd, zb + dh / 2), (1.5, 0.12, dh), 0.01)
        for cx2 in (-0.69, 0.69):
            S.box(trim, (dxm + cx2, yd - 0.8, zb + dh / 2 + 0.2), (0.1, 1.6, dh + 0.4), 0.01)
        S.push((dxm, yd + 0.06, 0))
        window(S, 0.0, zb + dh / 2, 1.1, 0.95, style, trim, 3 in sp['lit'], curtain(5), lights)
        S.pop()
        S.push((dxm, yd - 0.75, 0), 90)
        roof_gable(S, 1.9, 1.55, zb + dh, 0.78, 0.12, 34.0, sp['roof'], trim)
        S.pop()
    if sp['garage']:
        garage(S, W, sp['garage'], wall, sp['roof'], trim, front_len, sp.get('garage_side', 1), rng, bool(sp.get('no4')))
    return W, D
