"""Privet Drive, Wisteria Walk, Magnolia Crescent. Run: blender -b -P tools/blender/privet.py
Writes Assets/Resources/Places/PrivetDrive.fbx and Assets/StreamingAssets/world/privet_lights.json.
House local frame: origin at the middle of the front wall on the ground, front faces +y, body extends to -y.
Street cross-section from the centreline: road (ROAD_HALF) | kerb | grass verge with trees and lamps | pavement | front garden."""
import glob, json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from bl_common import Scene, reset_blender
from bl_nature import hedge as hedge_old, tree
from veg_hedge import hedge2 as hedge
import bl_extras
from bl_car import car
from bl_houses import house, make_spec, roof_hip

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'Assets', 'Resources', 'Places', 'PrivetDrive.fbx')
LIGHTS = os.path.join(ROOT, 'Assets', 'StreamingAssets', 'world', 'privet_lights.json')

ROAD_HALF = 3.2
KERB = 0.15
VERGE = 0.0                             # no grass strip: the pavement runs straight up to the kerb
PAVE = 2.6
CURB_OUT = ROAD_HALF + KERB             # 3.35
PAV_IN = CURB_OUT + VERGE               # 4.85
BASE = PAV_IN + PAVE                    # 6.85: distance from the centreline to the front boundary
FRONT = 11.0                            # front garden depth: houses sit well back from the road
PITCH = 18.0
HALF_PLOT = 9.0
BACK = 2.0                              # a narrow strip behind the house, no back garden
ROAD_Z = 0.03
PAINT_Z = 0.012                         # road paint stands this proud of the asphalt (avoids z-fighting)
WIS_Y, CRE_Y = -80.0, 80.0
SODIUM = (1.0, 0.70, 0.36)
WARM = (1.0, 0.78, 0.5)
GROUND = 'wx_grass_lawn_olive'
ROAD = 'wx_tarmac_fine'

drawn_fences = set()


# ----------------------------------------------------------------------------- boundaries and garden
def fence(S, x0, y0, x1, y1, h=1.8):
    p = S.xf @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
    key = (round(p.x, 1), round(p.y, 1), round(math.hypot(x1 - x0, y1 - y0), 1))
    if key in drawn_fences:
        return
    drawn_fences.add(key)
    d = math.hypot(x1 - x0, y1 - y0)
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    S.box(random.choice(['wx_fence_larchlap_brown', 'wx_fence_larchlap_dark', 'wx_fence_larchlap_grey', 'wx_fence_creosote', 'wx_fence_grey_planks', 'wx_fence_larchlap_brown']), (cx, cy, h / 2 + 0.05), (d, 0.04, h - 0.1), 0.0, rot_z=ang)
    weather_line(S, x0, y0, x1, y1, 0.04, h)
    S.box('concrete_pavement', (cx, cy, 0.08), (d, 0.05, 0.16), 0.0, rot_z=ang)
    S.box('fence_wood', (cx, cy, h + 0.02), (d, 0.07, 0.05), 0.0, rot_z=ang)
    n = max(1, int(d / 1.8))
    for i in range(n + 1):
        t = i / n
        S.box('fence_wood', (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, (h + 0.1) / 2), (0.1, 0.1, h + 0.1), 0.005)


def mushrooms(S, x, y, rnd, n=4):
    for _ in range(n):
        mx, my = x + rnd.uniform(-0.14, 0.14), y + rnd.uniform(-0.14, 0.14)
        hh, rr = rnd.uniform(0.04, 0.10), rnd.uniform(0.02, 0.045)
        S.cylinder('fungus_stem', (mx, my, 0.0), rr * 0.35, hh, 6)
        S.blob('fungus_cap', (mx, my, hh), rr, 1, 0.06, 0.5)


def weather_line(S, x0, y0, x1, y1, th, h, both=True):
    """Damp, algae and moss along the base of a wall or fence, on both faces."""
    d = Vector((x1 - x0, y1 - y0, 0))
    if d.length < 0.1:
        return
    nv = Vector((-d.y, d.x, 0)).normalized()
    for sgn in ((1, -1) if both else (1,)):
        o = nv * sgn
        a = (x0 + o.x * th / 2, y0 + o.y * th / 2)
        b = (x1 + o.x * th / 2, y1 + o.y * th / 2)
        S.decal_v('sign_decal_damp', a, b, 0.0, 1.1, 0.012, o)
        n = max(1, int(d.length / 1.6))
        for i in range(n):
            if random.random() < 0.8:
                t0, t1 = (i + random.uniform(0, 0.3)) / n, (i + random.uniform(0.6, 1.0)) / n
                p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
                p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
                S.decal_v('sign_decal_moss', p0, p1, 0.0, random.uniform(0.3, 0.75), 0.016, o)


def brick_wall(S, x0, y0, x1, y1, h=0.95, th=0.34):
    d = math.hypot(x1 - x0, y1 - y0)
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    S.box('bricks085', (cx, cy, h / 2), (d, th, h), 0.01, rot_z=ang)
    weather_line(S, x0, y0, x1, y1, th, h)
    for _ in range(max(1, int(d / 1.5))):                                            # moss and lichen on the coping
        t = random.random()
        S.decal_h('sign_decal_patch' if random.random() < 0.6 else 'sign_decal_lichen', (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t), random.uniform(0.25, 0.6), random.uniform(0.18, 0.3), h + 0.084, math.degrees(math.atan2(y1 - y0, x1 - x0)))
    S.box('concrete_pavement', (cx, cy, h + 0.04), (d + 0.04, th + 0.1, 0.08), 0.01, rot_z=ang)
    n = max(1, int(d / 2.6))
    for i in range(n + 1):                                            # piers
        t = i / n
        S.box('bricks085', (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, (h + 0.18) / 2), (th + 0.12, th + 0.12, h + 0.18), 0.01)


PROP_OUT = []                                                      # real scanned props placed by gardens (world coords, merged into privet_props.json)


def drop_prop(S, prefab, x, y, yaw):
    p = S.xf @ Vector((x, y, 0))
    d = S.xf.to_3x3() @ Vector((math.sin(math.radians(yaw)), math.cos(math.radians(yaw)), 0))
    PROP_OUT.append({'prefab': prefab, 'pos': [p.x, 0.0, p.y], 'yaw': math.degrees(math.atan2(d.x, d.y))})


def garden(S, door_x, drive_x=None, front_len=FRONT, D=10.0, cheap=False, dens=62.0, shift=0.0, back=BACK, half=HALF_PLOT, wall_side=None, seed=0, is_no4=False):
    rnd = random.Random(seed)
    hh = rnd.uniform(0.85, 1.5)                                     # every garden's front hedge is a different height and thickness
    hth = rnd.uniform(0.6, 0.95)
    S.box('concrete_pavement', (door_x + shift, front_len / 2 + 0.3, 0.02), (1.2, front_len + 0.2, 0.04))      # path to door
    dens = 20.0 if cheap else dens
    gaps = [(door_x + shift - 0.75, door_x + shift + 0.75)]
    if drive_x is not None:
        gaps.append((drive_x - 2.25, drive_x + 2.25))
    gaps.sort()
    x = -half + 0.4
    segs = []
    for g0, g1 in gaps:
        if g0 > x:
            segs.append((x, g0))
        x = g1
    if x < half - 0.4:
        segs.append((x, half - 0.4))
    bstyle = 'hedge' if is_no4 else rnd.choices(['hedge', 'wall', 'picket', 'rail', 'open'], [55, 17, 12, 7, 9])[0]
    for a, b in segs:
        if bstyle == 'hedge':
            hedge(S, a, front_len, b, front_len, h=hh, thick=hth, density=dens * 5.2, size=0.046)
        elif bstyle == 'wall':
            brick_wall(S, a, front_len, b, front_len, h=rnd.uniform(0.55, 0.95))
        elif bstyle == 'picket':
            bl_extras.picket_fence(S, a, front_len, b, front_len, rnd, mat=rnd.choice(['paint_white', 'paint_white', 'paint_cream', 'fence_wood']))
        elif bstyle == 'rail':
            bl_extras.iron_railing(S, a, front_len, b, front_len, rnd)
        else:
            for _s in range(max(1, int((b - a) / 1.8))):
                shrub(S, a + (_s + 0.5) * (b - a) / max(1, int((b - a) / 1.8)), front_len - 0.3, rnd.uniform(0.3, 0.55), rnd.choice(('leaf_tree', 'leaf_tree_b', 'leaf_hedge')))
    for sx in (-half, half):
        if wall_side == (1 if sx > 0 else -1):
            brick_wall(S, sx, 0.6, sx, front_len)
        elif sx > 0:
            hedge(S, sx, 1.2, sx, front_len * 0.3, h=0.95, thick=0.5, density=dens * 4.0, size=0.046)
            hedge(S, sx, front_len * 0.82, sx, front_len, h=0.95, thick=0.5, density=dens * 4.0, size=0.046)
        fence(S, sx, 1.2, sx, -D - back, 1.8)
    fence(S, -half, -D - back, half, -D - back, 1.8)
    bx = shift + (-1.9 if door_x > 0 else 1.9)
    S.box('wx_soil_dark', (bx, 0.55, 0.1), (2.4, 0.8, 0.2), 0.03)
    if is_no4:
        for sx in (-0.62, 0.62):
            S.box('bricks085', (door_x + shift + sx, front_len, 0.55), (0.3, 0.3, 1.1), 0.01)
            S.box('concrete_pavement', (door_x + shift + sx, front_len, 1.14), (0.4, 0.4, 0.08), 0.01)
        S.box('door_green', (door_x + shift, front_len, 0.55), (0.92, 0.04, 0.8), 0.01)
        for k in range(5):
            S.box('door_green', (door_x + shift - 0.36 + k * 0.18, front_len + 0.03, 0.55), (0.04, 0.03, 0.86), 0.004)
    for _ in range(0 if cheap else 34):                                    # a neat flower border (Petunia would approve)
        fx_, fy_ = bx + rnd.uniform(-1.1, 1.1), rnd.uniform(0.25, 0.85)
        S.blob('foliage', (fx_, fy_, 0.16), 0.11, 1, 0.3, 0.55)
        fm_ = rnd.choice(('flower_red', 'flower_pink', 'flower_yellow', 'flower_white', 'flower_purple'))
        for _k in range(rnd.randint(3, 5)):
            S.blob(fm_, (fx_ + rnd.uniform(-0.07, 0.07), fy_ + rnd.uniform(-0.07, 0.07), 0.22 + rnd.uniform(0, 0.06)), 0.028, 1, 0.1, 0.8)
    for _ in range(0 if cheap else 10):
        S.blob('foliage', (bx + rnd.uniform(-1.1, 1.1), rnd.uniform(0.25, 0.85), 0.2), 0.12, 2, 0.2, 0.8)
    if not cheap:                                                                                    # toadstools in the damp at the hedge foot
        for _ in range(rnd.choice((1, 2, 2, 3))):
            mushrooms(S, rnd.uniform(-half + 1.0, half - 1.0), front_len - rnd.uniform(0.5, 1.0), rnd, rnd.choice((3, 4, 5)))
    if not cheap:                                                                                    # each garden gets its own clutter
        surf = rnd.choices(['lawn', 'block', 'gravel'], [74, 14, 12])[0]
        if surf != 'lawn' and not is_no4:
            bl_extras.paving(S, shift - 1.0 if door_x > 0 else shift + 1.0, front_len * 0.5 + 0.2, 3.4, front_len - 1.6, surf, rnd)
        if rnd.random() < 0.35:
            bl_extras.wheelie_bin(S, rnd.choice((-1, 1)) * (half - 0.7), rnd.uniform(1.6, 3.4), rnd.uniform(-12, 12), rnd.choice(bl_extras.BIN_COLOURS))
        if rnd.random() < 0.22:
            bl_extras.bicycle(S, rnd.uniform(-half + 1.2, half - 1.2), rnd.uniform(2.0, front_len - 2.0), rnd.uniform(0, 360), rnd, rnd.choice(['paint_green', 'paint_brown', 'car_red', 'car_blue']))
        for _p in range(rnd.choice((0, 1, 2, 3))):
            bl_extras.plant_pot(S, door_x + shift + rnd.choice((-1, 1)) * rnd.uniform(0.9, 1.5), rnd.uniform(0.5, 1.1), rnd, rnd.uniform(0.22, 0.4))
        if rnd.random() < 0.12:
            bl_extras.bird_bath(S, rnd.uniform(-half + 1.6, half - 1.6), rnd.uniform(2.4, front_len - 2.4))
        if rnd.random() < 0.3:
            bl_extras.rotary_dryer(S, rnd.uniform(-half + 2.0, half - 2.0), -D - back * 0.45)
    if not cheap:                                                                                    # scanned props: every garden holds a different handful
        for pf, wgt, zone in (('Props/wx_pot_clay', 40, 'door'), ('Props/wx_plant4', 30, 'door'), ('Props/wx_wateringcan', 18, 'door'), ('Props/wx_bucket', 14, 'side'),
                              ('Props/wx_crate', 12, 'side'), ('Props/wx_handtruck', 8, 'side'), ('Props/wx_compost', 10, 'side'), ('Props/wx_planterbox', 14, 'door'),
                              ('Props/wx_broom', 8, 'side'), ('Props/wx_football', 14, 'lawn'), ('Props/wx_gnome', 10, 'lawn'), ('Props/wx_trashcan', 12, 'side')):
            if rnd.random() * 100 < wgt:
                if zone == 'door':
                    px, py = door_x + shift + rnd.choice((-1, 1)) * rnd.uniform(0.9, 1.7), rnd.uniform(0.35, 1.2)
                elif zone == 'side':
                    px, py = rnd.choice((-1, 1)) * (half - rnd.uniform(0.6, 1.2)), rnd.uniform(1.4, front_len - 1.6)
                else:
                    px, py = rnd.uniform(-half + 2.0, half - 2.0), rnd.uniform(2.5, front_len - 2.0)
                if drive_x is not None and abs(px - drive_x) < 2.2:
                    continue
                drop_prop(S, pf, px, py, rnd.uniform(0, 360))
    bxp, byp = half - 0.9, front_len - 1.3                                                         # galvanised dustbin, 1991: ribs, rim, lid, handle
    bin_mat = rnd.choice(['wx_metal_galvanised', 'wx_metal_galvanised_worn', 'wx_metal_galvanised_rust'])
    S.cylinder(bin_mat, (bxp, byp, 0), 0.26, 0.78, 28, 0.92)
    for zz in (0.12, 0.4, 0.66):
        S.cylinder('bin_grey', (bxp, byp, zz), 0.262 - 0.012 * zz, 0.03, 28, 1.0)
    S.cylinder('bin_grey', (bxp, byp, 0.78), 0.215, 0.05, 28, 0.9)
    S.cylinder('bin_grey', (bxp, byp, 0.83), 0.19, 0.03, 24, 0.8)
    S.limb('bin_grey', (bxp - 0.05, byp, 0.87), (bxp + 0.05, byp, 0.87), 0.014, 0.014, 6)
    for sx in (-1, 1):
        S.limb('bin_grey', (bxp + sx * 0.22, byp, 0.55), (bxp + sx * 0.27, byp, 0.56), 0.015, 0.015, 6)
    for dxm in (0.42, 0.52):                                               # milk bottles on the doorstep
        S.cylinder('paint_white', (door_x + shift + dxm, 0.38, 0.15), 0.03, 0.2, 8, 0.85)
    for _ in range(0):             # (ball shrubs removed) or two against the hedge
        sx_ = rnd.choice((-1, 1)) * rnd.uniform(2.6, half - 1.3) + shift
        if abs(sx_ - (door_x + shift)) < 1.9 or (drive_x is not None and abs(sx_ - drive_x) < 3.0):
            continue
        shrub(S, sx_, front_len - 1.45, rnd.uniform(0.45, 0.8), rnd.choice(('leaf_tree', 'leaf_tree_b', 'leaf_hedge')))
    if rnd.random() < (0.22 if cheap else 0.12):
        gx = rnd.choice((-1, 1)) * rnd.uniform(3.0, half - 1.6) + shift
        if abs(gx - (door_x + shift)) > 1.6 and (drive_x is None or abs(gx - drive_x) > 3.0):
            gy = rnd.uniform(3.0, front_len - 2.6)
            S.cylinder('gnome_blue', (gx, gy, 0.0), 0.06, 0.16, 10, 0.8)
            S.blob('flesh', (gx, gy, 0.2), 0.045, 1, 0.0, 1.0)
            S.blob('paint_white', (gx, gy + 0.03, 0.15), 0.04, 1, 0.0, 1.1)
            S.cylinder('gnome_red', (gx, gy, 0.22), 0.05, 0.16, 10, 0.05)
    for _ in range(10 if cheap else 25):                                    # daisies in the lawn
        S.blob('flower_white', (rnd.uniform(-half + 0.6, half - 0.6) + shift * 0.0, rnd.uniform(1.4, front_len - 1.0), 0.03), 0.018, 1, 0.0, 0.6)
    # lawn grass tufts: along the boundaries and scattered over the front lawn and back garden
    for _ in range(160 if cheap else 1100):
        tx = rnd.uniform(-half + 0.5, half - 0.5)
        ty = rnd.uniform(1.0, front_len - 0.6)
        if abs(tx - (door_x + shift)) < 1.1 or (drive_x is not None and abs(tx - drive_x) < 2.4):
            continue
        S.tuft('leaf_grass', (tx, ty, 0.0), rnd.uniform(0.07, 0.17))
    for _ in range(14 if cheap else 34):
        S.tuft('leaf_grass', (rnd.choice((-1, 1)) * (half - 0.25), rnd.uniform(-D - back + 0.4, front_len - 0.6), 0.0), rnd.uniform(0.35, 0.6))


def shrub(S, x, y, r, leaf):
    """A rounded evergreen shrub: solid core plus leaf cards facing outwards."""
    S.blob('foliage', (x, y, r * 0.8), r * 0.9, 2, 0.05, 0.85)
    for _ in range(int(150 * r)):
        v = Vector((random.gauss(0, 1), random.gauss(0, 1), abs(random.gauss(0, 0.8))))
        if v.length < 1e-3:
            continue
        v = v.normalized() * r * 0.95
        S.leaf_card(leaf, (x + v.x, y + v.y, r * 0.8 + v.z * 0.85), v + Vector((0, 0, 0.2)), 0.11, shade=v + Vector((0, 0, 0.3)))


# ----------------------------------------------------------------------------- street furniture
def lamp(S, x, y, rot):
    """1970s-80s UK street light: tapered concrete column, short bracket, flat-bottomed lantern with a sodium lens; a real spot light lights the road."""
    S.push((x, y, 0), rot)
    S.cylinder('wx_concrete_stained', (0, 0, 0), 0.13, 5.6, 12, 0.52)                  # tapered concrete column
    S.box('wx_concrete_stained', (0, 0, 0.55), (0.30, 0.30, 0.9), 0.02)                # base cabinet
    S.box('iron_black', (0.0, 0.151, 0.55), (0.14, 0.01, 0.55))                          # service door
    S.limb('wx_metal_dark_painted', (0, 0, 5.45), (-0.45, 0, 5.78), 0.045, 0.04, 8)     # bracket arm
    S.limb('wx_metal_dark_painted', (-0.4, 0, 5.78), (-0.95, 0, 5.8), 0.04, 0.04, 8)
    S.box('wx_metal_dark_painted', (-1.2, 0, 5.8), (0.62, 0.30, 0.13), 0.04)          # lantern housing
    S.box('lamp_glow', (-1.2, 0, 5.725), (0.52, 0.22, 0.02))                           # sodium lens, flat underneath
    S.light((-1.2, 0, 5.7), SODIUM, 90.0, 26.0, 'spot', (0, 0, -1), 130.0)
    S.pop()


def postbox(S, x, y, rot):
    S.push((x, y, 0), rot)
    S.cylinder('postbox_red', (0, 0, 0.08), 0.27, 1.05, 32)
    S.cylinder('postbox_red', (0, 0, 1.1), 0.27, 0.12, 32, 0.78)
    S.box('iron_black', (0.0, 0.27, 0.78), (0.3, 0.03, 0.05))
    S.box('postbox_red', (0, 0, 0.04), (0.64, 0.64, 0.08), 0.02)
    S.cylinder('postbox_red', (0, 0, 1.2), 0.30, 0.05, 32)                                  # overhanging cap rim
    S.cylinder('postbox_red', (0, 0, 1.25), 0.2, 0.07, 32, 0.45)                            # dome
    S.blob('postbox_red', (0, 0, 1.34), 0.05, 1, 0.0, 1.0)                                  # finial
    S.box('plate_white', (0.0, 0.272, 0.92), (0.22, 0.01, 0.1))                             # collection plate
    S.box('iron_black', (0.0, 0.272, 0.7), (0.34, 0.012, 0.03))                             # slot lip
    S.pop()


def pole(S, x, y, h=2.4, r=0.04):
    S.cylinder('lamp_column', (x, y, 0), r, h, 8)


def road_sign(S, x, y, rot, mat, shape='circle', size=0.62, z=2.05):
    """Pole with a plate facing local +y (rotate with rot). shape: circle | tri_down | tri_up | square."""
    S.push((x, y, 0), rot)
    S.cylinder('lamp_column', (0, 0, 0), 0.04, z + 0.05, 8)
    S.push((0, 0.05, 0))
    if shape == 'circle':
        S.cylinder(mat, (0, 0, z), size / 2, 0.02, 24, axis='y')
    elif shape == 'square':
        S.box(mat, (0, 0, z), (size, 0.02, size))
    else:
        h = size * 0.9
        if shape == 'tri_down':
            pts = [(-size / 2, 0, z + h / 2), (size / 2, 0, z + h / 2), (0, 0, z - h / 2)]
        else:
            pts = [(0, 0, z + h / 2), (size / 2, 0, z - h / 2), (-size / 2, 0, z - h / 2)]
        S.poly(mat, pts)
        S.poly(mat, pts[::-1])
    S.pop()
    S.pop()


def name_sign(S, x, y, rot, mat):
    """UK street nameplate: a 1.0 x 0.2 m plate on two short square posts (plate centre ~0.95 m), white frame behind the plate."""
    S.push((x, y, 0), rot)
    for sx in (-0.42, 0.42):
        S.box('wx_metal_dark_painted', (sx, 0, 0.55), (0.06, 0.06, 1.1), 0.004)
    S.box('paint_white', (0, 0.045, 0.95), (1.06, 0.02, 0.26), 0.004)
    S.box(mat, (0, 0.058, 0.95), (1.0, 0.012, 0.2))
    S.pop()


def belisha(S, x, y):
    S.cylinder('road_white', (x, y, 0), 0.06, 2.5, 10)
    for k in range(3):
        S.cylinder('iron_black', (x, y, 0.4 + k * 0.55), 0.065, 0.2, 10)
    S.blob('beacon_amber', (x, y, 2.65), 0.17, 2, 0.0)
    S.light((x, y, 2.65), (1.0, 0.6, 0.15), 2.0, 5.0, 'point')


def cat(S, x, y, z, yaw):
    """A tabby sitting upright on the wall, facing the road: haunches, chest, head, ears, curled tail, McGonagall's spectacle rings."""
    k = 2.6
    S.push((x, y, z), yaw)
    S.blob('cat_fur', (0, -0.04 * k, 0.12 * k), 0.15 * k, 2, 0.03, 0.85)                   # haunches
    S.blob('cat_fur', (0, 0.05 * k, 0.24 * k), 0.12 * k, 2, 0.03, 1.2)                      # chest, upright
    S.blob('cat_fur', (0, 0.07 * k, 0.40 * k), 0.095 * k, 2, 0.02, 0.92)                    # head
    S.blob('cat_fur', (0, 0.15 * k, 0.375 * k), 0.045 * k, 1, 0.02, 0.8)                    # muzzle
    for sx in (-1, 1):
        S.limb('cat_fur', (sx * 0.06 * k, 0.07 * k, 0.45 * k), (sx * 0.072 * k, 0.065 * k, 0.525 * k), 0.032 * k, 0.012 * k, 6)    # ears
        S.limb('cat_fur', (sx * 0.06 * k, 0.13 * k, 0.20 * k), (sx * 0.06 * k, 0.15 * k, 0.0), 0.028 * k, 0.026 * k, 6)           # front legs
        S.blob('cat_fur', (sx * 0.06 * k, 0.17 * k, 0.015 * k), 0.032 * k, 1, 0.02, 0.6)                                         # paws
        S.limb('cat_dark', (sx * 0.045 * k, 0.15 * k, 0.43 * k), (sx * 0.045 * k, 0.158 * k, 0.412 * k), 0.021 * k, 0.021 * k, 12)  # spectacle ring
        S.blob('cat_eye', (sx * 0.04 * k, 0.158 * k, 0.418 * k), 0.016 * k, 1, 0.0, 1.0)
    S.limb('cat_fur', (0.0, -0.17 * k, 0.05 * k), (0.2 * k, -0.28 * k, 0.04 * k), 0.04 * k, 0.03 * k, 6)                       # tail
    S.limb('cat_fur', (0.2 * k, -0.28 * k, 0.04 * k), (0.32 * k, -0.16 * k, 0.10 * k), 0.03 * k, 0.02 * k, 6)
    S.pop()


def far_house(S, x, y, rot, rng_):
    """Cheap backdrop house (walls + roof only) so streets never end in a void."""
    W, D, Hh = rng_.uniform(8, 11), rng_.uniform(9, 12), 5.2
    S.push((x, y, 0), rot)
    S.box(rng_.choice(['red_brick_03', 'bricks097', 'bricks085', 'yellow_brick', 'brown_brick_02']), (0, -D / 2, Hh / 2), (W, D, Hh), 0.0)
    for k in range(3):
        S.box('glass', (-W / 2 + (k + 0.5) * W / 3, 0.03, 1.6), (1.2, 0.04, 1.3))
        S.box('glass', (-W / 2 + (k + 0.5) * W / 3, 0.03, 4.0), (1.2, 0.04, 1.3))
    roof_hip(S, W, D, Hh, 0.4, 32.0, rng_.choice(['roof_slates_03', 'clay_roof_tiles_03', 'grey_roof_tiles']))
    S.pop()


# ----------------------------------------------------------------------------- road paint
def paint(S, x0, y0, x1, y1, mat):
    S.box(mat, ((x0 + x1) / 2, (y0 + y1) / 2, ROAD_Z + PAINT_Z / 2), (abs(x1 - x0), abs(y1 - y0), PAINT_Z))


def double_yellow(S, x, y0, y1):
    return                                                        # a quiet residential close has no kerb restrictions
    paint(S, x - 0.05, y0, x + 0.05, y1, 'road_yellow')
    paint(S, x + 0.13, y0, x + 0.23, y1, 'road_yellow')


def double_yellow_x(S, y, x0, x1):
    return
    paint(S, x0, y - 0.05, x1, y + 0.05, 'road_yellow')
    paint(S, x0, y + 0.13, x1, y + 0.23, 'road_yellow')


def dashes_y(S, x, y0, y1, dash=0.6, gap=0.45, w=0.2, mat='road_white'):
    y = y0
    while y < y1:
        paint(S, x - w / 2, y, x + w / 2, min(y + dash, y1), mat)
        y += dash + gap


def dashes_x(S, y, x0, x1, dash=0.6, gap=0.45, w=0.2, mat='road_white'):
    x = x0
    while x < x1:
        paint(S, x, y - w / 2, min(x + dash, x1), y + w / 2, mat)
        x += dash + gap


def give_way_triangle(S, cx, cy, dx, dy):
    """Painted give-way triangle, apex pointing along (dx, dy)."""
    d = Vector((dx, dy, 0)).normalized()
    p = Vector((-d.y, d.x, 0))
    c = Vector((cx, cy, 0))
    z = ROAD_Z + PAINT_Z + 0.002
    for flip in (1, -1):
        a, b, apex = c - p * 0.55, c + p * 0.55, c + d * 1.5
        pts = [(a.x, a.y, z), (b.x, b.y, z), (apex.x, apex.y, z)]
        S.poly('road_white', pts if flip > 0 else pts[::-1])


# ----------------------------------------------------------------------------- street edges
def edge_set(S, axis, c, a0, a1, side):
    """Kerb, verge edging and pavement for one side of a straight road. axis 'y': road runs along y at x=c, else along x at y=c."""
    L = a1 - a0
    if L <= 0.01:
        return
    mid = (a0 + a1) / 2
    def put(mat, off, width, h):
        pos = c + side * off
        if axis == 'y':
            S.box(mat, (pos, mid, h / 2), (width, L, h), 0.01)
        else:
            S.box(mat, (mid, pos, h / 2), (L, width, h), 0.01)
    put('wx_concrete_stained', ROAD_HALF + KERB / 2, KERB, 0.15)           # kerb
    if VERGE > 0:
        put('concrete_pavement', PAV_IN + 0.04, 0.08, 0.13)              # edging between verge and pavement
    put(random.choice(['wx_slab_grey_dirty', 'wx_slab_grey_dirty', 'wx_slab_grey_green', 'wx_slab_grey_clean']), PAV_IN + PAVE / 2 + 0.04, PAVE - 0.08, 0.12)  # pavement


def build():
    reset_blender()
    random.seed(21)
    rng = random.Random(404)
    S = Scene('PrivetDrive')
    mouth = ROAD_HALF + 0.2

    # ---------------------------------------------------------------- ground and roads
    S.box(GROUND, (0, 0, -0.25), (900, 900, 0.5))
    Y0, Y1 = -105.0, 105.0
    S.box(ROAD, (0, (Y0 + Y1) / 2, ROAD_Z / 2), (ROAD_HALF * 2, Y1 - Y0, ROAD_Z))
    S.box(ROAD, (-45, WIS_Y, ROAD_Z / 2 - 0.001), (84, ROAD_HALF * 2 - 0.4, ROAD_Z - 0.002))
    S.box(ROAD, (0, CRE_Y, ROAD_Z / 2 - 0.001), (160, ROAD_HALF * 2 - 0.4, ROAD_Z - 0.002))
    for a, b in ((Y0, WIS_Y - mouth), (WIS_Y + mouth, CRE_Y - mouth), (CRE_Y + mouth, Y1)):
        edge_set(S, 'y', 0, a, b, -1)
    for a, b in ((Y0, CRE_Y - mouth), (CRE_Y + mouth, Y1)):
        edge_set(S, 'y', 0, a, b, 1)
    for side in (-1, 1):                                              # Wisteria Walk (west of Privet Drive)
        edge_set(S, 'x', WIS_Y, -86, -CURB_OUT, 1) if side == 1 else edge_set(S, 'x', WIS_Y, -86, -CURB_OUT, -1)
    for side in (-1, 1):                                              # Magnolia Crescent, split at the Privet Drive junction
        edge_set(S, 'x', CRE_Y, -80, -mouth, side)
        edge_set(S, 'x', CRE_Y, mouth, 80, side)

    pr = random.Random(12)
    for k in range(0):                                                 # patched tarmac (removed: read as black crosses): darker rectangles where the road has been dug up and repaired
        px = pr.choice((-1, 1)) * pr.uniform(0.6, 2.7)
        py = pr.uniform(-95, 95)
        if abs(py - WIS_Y) < 8 or abs(py - CRE_Y) < 8 or abs(py + 22) < 12:
            continue
        S.box(pr.choice(['wx_tarmac_patch', 'wx_tarmac_dark', 'wx_road_trench_patches']), (px, py, ROAD_Z + 0.0025), (pr.uniform(0.5, 1.2), pr.uniform(0.9, 2.4), 0.005), rot_z=pr.uniform(-3, 3))
    for yy in range(-90, 100, 22):                                     # gully grates at the kerb
        for sg in (-1, 1):
            gx = sg * (ROAD_HALF - 0.32)
            S.box('drain_grey', (gx, yy + 4.0 * sg, ROAD_Z + 0.004), (0.46, 0.62, 0.008), 0.0)
            for q in range(5):
                S.box('iron_black', (gx, yy + 4.0 * sg - 0.24 + q * 0.12, ROAD_Z + 0.0085), (0.38, 0.04, 0.004))
    lr = random.Random(77)
    for k in range(900):                                              # November: fallen leaves drifting on the pavements and kerbsides
        sg = lr.choice((-1, 1))
        lx = sg * lr.choice((lr.uniform(PAV_IN, BASE - 0.1), lr.uniform(PAV_IN, PAV_IN + 0.8), lr.uniform(ROAD_HALF - 0.5, ROAD_HALF)))
        ly = lr.uniform(-98, 98)
        lz = 0.125 if abs(lx) > CURB_OUT else ROAD_Z + 0.006
        S.box(lr.choice(('leaf_fall_a', 'leaf_fall_b', 'leaf_fall_c', 'leaf_fall_d')), (lx, ly, lz), (lr.uniform(0.045, 0.085), lr.uniform(0.03, 0.06), 0.003), 0.0, lr.uniform(0, 6.28))
    S.decal_h('sign_decal_blob', (-11.45, 73.85), 0.62, 0.5, 1.036)                       # soft contact shadow under the cat on the coping
    wr_ = random.Random(55)
    mr = random.Random(41)
    for k in range(120):                                               # moss and damp in the kerb line and where the pavement meets the hedges
        sg = mr.choice((-1, 1))
        lx = sg * (CURB_OUT + mr.uniform(0.05, 0.35)) if mr.random() < 0.55 else sg * (BASE - mr.uniform(0.08, 0.4))
        S.decal_h('sign_decal_patch', (lx, mr.uniform(-98, 98)), mr.uniform(0.22, 0.6), mr.uniform(0.16, 0.38), 0.128, mr.uniform(0, 180))
    # ---------------------------------------------------------------- road markings
    def skip(y):
        return abs(y - WIS_Y) < 8 or abs(y - CRE_Y) < 8 or False
    y = Y0 + 2
    while y < Y1 - 6:                                                 # hazard centre line on Privet Drive
        pass
        y += 6.0
    x = -12.0
    while x > -82:                                                    # centre dashes: Wisteria Walk
        paint(S, x, WIS_Y - 0.05, x - 2.0, WIS_Y + 0.05, 'road_white')
        x -= 6.0
    for sgn in (-1, 1):                                               # Magnolia Crescent
        x = 12.0
        while x < 76:
            paint(S, sgn * x, CRE_Y - 0.05, sgn * (x + 2.0), CRE_Y + 0.05, 'road_white')
            x += 6.0
    # double yellow lines on both kerbs around every junction
    for jy in (WIS_Y, CRE_Y):
        for a, b in ((jy - 16, jy - mouth - 0.4), (jy + mouth + 0.4, jy + 16)):
            double_yellow(S, -ROAD_HALF + 0.06, a, b)
            if jy == CRE_Y:
                double_yellow(S, ROAD_HALF - 0.28, a, b)
    for a, b in ((-3.0 - 14, -mouth - 0.4),):
        pass
    double_yellow_x(S, WIS_Y - ROAD_HALF + 0.06, -mouth - 0.6, -22)
    double_yellow_x(S, WIS_Y + ROAD_HALF - 0.28, -mouth - 0.6, -22)
    double_yellow_x(S, CRE_Y - ROAD_HALF + 0.06, -22, -mouth - 0.6)
    double_yellow_x(S, CRE_Y - ROAD_HALF + 0.06, mouth + 0.6, 22)
    double_yellow_x(S, CRE_Y + ROAD_HALF - 0.28, -22, -mouth - 0.6)
    double_yellow_x(S, CRE_Y + ROAD_HALF - 0.28, mouth + 0.6, 22)
    # give-way lines and triangles: Wisteria Walk and both arms of Magnolia Crescent give way to Privet Drive
    dashes_y(S, -ROAD_HALF - 1.1, WIS_Y - ROAD_HALF + 0.3, WIS_Y + ROAD_HALF - 0.3)
    give_way_triangle(S, -ROAD_HALF - 7.0, WIS_Y - 1.6, 1, 0)
    for sgn in (-1, 1):
        dashes_y(S, sgn * (ROAD_HALF + 1.1), CRE_Y - ROAD_HALF + 0.3, CRE_Y + ROAD_HALF - 0.3)
        give_way_triangle(S, sgn * (ROAD_HALF + 7.0), CRE_Y - 1.6 if sgn < 0 else CRE_Y + 1.6, -sgn, 0)
    # ---------------------------------------------------------------- road signs everywhere
    sx_e, sx_w = CURB_OUT + 0.55, -(CURB_OUT + 0.55)
    for y0, rot_e, rot_w in ((-98, 0, 180), (98, 180, 0), (-48, 0, 180), (46, 180, 0)):
        pass
    for y0 in (-96, -50, 50, 96):                                      # 20 mph, facing each carriageway
        road_sign(S, sx_e, y0, 0 if y0 < 0 else 180, 'sign_30mph', 'circle')
        road_sign(S, sx_w, y0 + 2, 180 if y0 < 0 else 0, 'sign_30mph', 'circle')
    road_sign(S, -CURB_OUT - 0.55, WIS_Y + CURB_OUT + 1.2, 270, 'sign_giveway', 'tri_down')
    road_sign(S, CURB_OUT + 0.55, CRE_Y - CURB_OUT - 1.2, 180, 'sign_giveway', 'tri_down')
    road_sign(S, -CURB_OUT - 5.0, WIS_Y - CURB_OUT - 0.55, 270, 'sign_nothrough', 'square')
    name_sign(S, -CURB_OUT - 0.6, WIS_Y + CURB_OUT + 0.7, 0, 'sign_wisteria_walk')
    name_sign(S, CURB_OUT + 0.6, CRE_Y - CURB_OUT - 0.7, 180, 'sign_magnolia_crescent')

    # ---------------------------------------------------------------- houses
    car_kinds = ['hatch', 'saloon', 'estate', 'hatch', 'saloon']
    paints = ['car_blue', 'car_green', 'car_maroon', 'car_silver', 'car_cream', 'car_red', 'car_white', 'car_black']
    drive_ys = {'W': [], 'E': []}
    CAR_WEIGHTS = {'car_escort_mk4': 6, 'car_astra': 5, 'car_mini': 4, 'car_renault5': 3, 'car_transit': 1}
    custom_cars = [n for n in CAR_WEIGHTS if os.path.exists(os.path.join(ROOT, 'Assets', 'Resources', 'Cars', n + '.fbx'))]
    custom_w = [CAR_WEIGHTS[n] for n in custom_cars]
    has_merc = False and os.path.exists(os.path.join(ROOT, 'Assets', 'Resources', 'Cars', 'mercedes_190e.fbx'))   # Golf asset has mis-rotated duplicate wheels; the 190E has a racing wing
    props = []
    npc_props = []

    def plot(kind, c, spec, cheap=False, half=HALF_PLOT, wall_side=None, side_key=None):
        gside = spec.get('garage_side', 1)
        if not spec.get('garage'):
            spec['garage'] = 'flat'
        maxW = 2 * half - 1.4 - 3.4 - (3.0 if spec.get('wing') else 0.0)
        spec['W'] = W = min(spec['W'], maxW)
        spec['shift'] = max(-0.5, min(0.5, spec['shift'])) if not spec.get('semi') else spec['shift']
        fl = FRONT + spec['setback']
        d = BASE + fl
        pos, rot = {'W': ((-d, c), -90), 'E': ((d, c), 90), 'N': ((c, WIS_Y + d), 180), 'S': ((c, WIS_Y - d), 0),
                    'CN': ((c, CRE_Y + d), 180), 'CS': ((c, CRE_Y - d), 0)}[kind]
        S.push((pos[0], pos[1], 0), rot)
        S.push((spec['shift'], 0, 0))
        house(S, spec, fl, lights=not cheap)
        S.pop()
        drive_x = spec['shift'] + gside * (W / 2 + 1.7)
        if side_key:
            drive_ys[side_key].append(c - drive_x if side_key == 'W' else c + drive_x)
        garden(S, spec['door_x'], drive_x, fl, spec['D'], cheap=cheap, shift=spec['shift'], back=BACK, half=half,
               wall_side=wall_side, seed=spec['seed'], is_no4=bool(spec.get('no4')))
        if spec.get('no4') and custom_cars:                   # Vernon's sensible company saloon
            p = S.xf @ Vector((drive_x, fl * 0.42, 0))
            dirv = S.xf.to_3x3() @ Vector((0, -1, 0))
            vernon = 'car_astra' if 'car_astra' in custom_cars else custom_cars[0]
            props.append({'prefab': 'Cars/' + vernon, 'pos': [p.x, 0.035, p.y], 'yaw': math.degrees(math.atan2(dirv.x, dirv.y))})
        elif spec.get('no4'):                                 # (fallback) company saloon
            if has_merc:
                p = S.xf @ Vector((drive_x, fl * 0.42, 0))
                dirv = S.xf.to_3x3() @ Vector((0, -1, 0))
                props.append({'prefab': 'Cars/mercedes_190e', 'pos': [p.x, 0.035, p.y], 'yaw': math.degrees(math.atan2(dirv.x, dirv.y))})
            else:
                car(S, 'saloon', 'car_maroon', at=(drive_x + rng.uniform(-0.25, 0.25), fl * rng.uniform(0.3, 0.5), 0.05), rot_z=180 + rng.uniform(-4, 4))
        elif rng.random() < 0.9:
            custom_pick = rng.choices(custom_cars, custom_w)[0] if (custom_cars and rng.random() < 0.96) else None
            if custom_pick:                                   # real downloaded models (tools/blender/import_car.py) become prefab instances
                p = S.xf @ Vector((drive_x + rng.uniform(-0.2, 0.2), fl * rng.uniform(0.32, 0.5), 0))
                dirv = S.xf.to_3x3() @ Vector((rng.uniform(-0.07, 0.07), -1, 0))     # nose toward the house, a few degrees off square
                props.append({'prefab': 'Cars/' + custom_pick, 'pos': [p.x, 0.035, p.y], 'yaw': math.degrees(math.atan2(dirv.x, dirv.y))})
            else:
                car(S, rng.choice(car_kinds), rng.choice(paints), at=(drive_x + rng.uniform(-0.25, 0.25), fl * rng.uniform(0.3, 0.5), 0.05), rot_z=180 + rng.uniform(-4, 4))
        if True:
            S.decal_h('sign_decal_blob', (drive_x, fl * 0.42), 2.3, 4.9, 0.075, 90)   # soft contact shadow under the parked car
        S.pop()

    ys = [4 + PITCH * k for k in range(-3, 3)]
    for side in ('W', 'E'):
        n = 0
        while n < len(ys):
            y0 = ys[n]
            no4 = side == 'W' and abs(y0 - 4) < 0.1
            if not no4 and n + 1 < len(ys) and ys[n + 1] != 4 and rng.random() < 0.4 and not (side == 'W' and abs(ys[n + 1] - 4) < 0.1):
                a = make_spec(rng, n)                                  # a semi-detached pair sharing a party wall
                a.update(kind='gable_side', floors=2, W=6.4, garage=rng.choice(['flat', 'pitched', 'hip']), wing=None, cross=False, bay=rng.random() < 0.5, setback=0, render=None, semi=True)
                b = dict(a); b.update(door_x=-a['door_x'], door_color=rng.choice(['door_blue', 'door_green', 'door_red', 'door_black', 'door_cream']), seed=rng.randrange(10 ** 6), bay=not a['bay'], dormer=False, porch=rng.random() < 0.5)
                off = HALF_PLOT - 6.4 / 2 - 0.1
                # the shared boundary is at local -x for the lower plot of the west side and +x for the east side (and vice versa)
                sa, sb = (-off, off) if side == 'W' else (off, -off)
                a['shift'], b['shift'] = sa, sb
                a['garage_side'], b['garage_side'] = (-1 if sa > 0 else 1), (-1 if sb > 0 else 1)   # garages on the outer flanks
                b['garage'] = rng.choice(['flat', 'pitched', 'hip'])
                plot(side, y0, a, side_key=side)
                plot(side, ys[n + 1], b, side_key=side)
                n += 2
                continue
            sp = make_spec(rng, n, no4)
            sp['no4'] = no4
            plot(side, y0, sp, side_key=side)
            n += 1
    # extra end plots next to the junctions, then the corner plot with the garden wall the cat sat on
    for side in ('W', 'E'):
        ext = make_spec(rng, 50)
        ext.update(wing=None, cross=False)
        plot(side, -66.5, ext, half=7.5, side_key=side)
    for side in ('W', 'E'):
        corner = make_spec(rng, 99)
        corner.update(kind='hip', floors=2, W=7.6, D=10.0, wing=None, cross=False, dormer=False, bay=True, setback=0, shift=0.0, wall='bricks097', garage='pitched', garage_side=1)
        plot(side, 62.5, corner, half=11.0, wall_side=(-1 if side == 'W' else None), side_key=side)
    name_sign(S, -(BASE + 2.4), CRE_Y - CURB_OUT - 1.9, 0, 'sign_privet_drive')
    npc_props.append({'prefab': 'Props/cat_tabby', 'pos': [-(BASE + 5.5), 1.03, 62.5 + 11.0], 'yaw': 90.0})   # McGonagall on the corner wall, facing the road
    # (Dumbledore removed at the user's request; the model stays in Assets/Resources/Npcs for later)
    kr = random.Random(909)                                           # a few cars parked at the kerb, as on any real close (UK: facing the direction of travel on their side)
    for yy in range(-92, 94, 8):
        for sgn in (-1, 1):
            if kr.random() < 0.22 and custom_cars and abs(yy - WIS_Y) > 11 and abs(yy - CRE_Y) > 11:
                S.decal_h('sign_decal_blob', (sgn * (ROAD_HALF - 1.05), yy), 2.3, 4.8, ROAD_Z + 0.012, 90)
                props.append({'prefab': 'Cars/' + kr.choices(custom_cars, custom_w)[0], 'pos': [sgn * (ROAD_HALF - 1.05) + kr.uniform(-0.12, 0.12), 0.0, yy + kr.uniform(-1.5, 1.5)],
                              'yaw': (0.0 if sgn < 0 else 180.0) + kr.uniform(-2.5, 2.5)})
    # Wisteria Walk (west): north side faces south; Mrs Figg lives at x=-33 (small, tidy, cats)
    for x in (-19, -37, -55, -73):
        sp = make_spec(rng, 0)
        if x == -37:
            sp.update(kind='hip', floors=2, W=6.2, D=8.2, wall='bricks097', trim='paint_brown', door_color='door_green', porch=True,
                      bay=False, garage=None, wing=None, cross=False, dormer=False, lit={0, 1}, curtains=True, setback=0, shift=0, door_x=1.3)
        plot('N', x, sp, cheap=True)
    plot('S', -19, make_spec(rng, 1), cheap=True)
    for x in (-73, -55, -37, -19, 19, 37, 55, 73):
        plot('CN', x, make_spec(rng, 2), cheap=True)
    for x in (-73, -55, -37, 37, 55, 73):
        plot('CS', x, make_spec(rng, 3), cheap=True)

    # ---------------------------------------------------------------- verge: lamps (staggered) and trees with tree pits
    def near_drive(side, y, r=2.6):
        return any(abs(y - dy) < r for dy in drive_ys[side])
    vx = CURB_OUT + 0.7                                              # tree pits and lamps stand on the pavement near the kerb
    for k in range(-4, 5):
        ye, yw = -84 + 28 * k + 14, -84 + 28 * k
        if not (abs(ye - WIS_Y) < 9 or abs(ye - CRE_Y) < 9 or abs(ye) > 100 or near_drive('E', ye, 2.0)):
            lamp(S, vx, ye, 0)
        if not (abs(yw - WIS_Y) < 9 or abs(yw - CRE_Y) < 9 or abs(yw) > 100 or near_drive('W', yw, 2.0)):
            lamp(S, -vx, yw, 180)
    k = 0
    for side, sgn in (('W', -1), ('E', 1)):
        for y in (-70, -58, -36, -9, 15, 33, 59, 71, 90):
            yy = y + (7 if side == 'E' else 0)
            if abs(yy - WIS_Y) < 8 or abs(yy - CRE_Y) < 8 or near_drive(side, yy, 2.4) or abs(yy + 22) < 7:
                continue
            k += 1
            S.blob('pit_gravel', (sgn * vx, yy, 0.125), 0.56, 2, 0.35, 0.07)
            S.decal_h('sign_decal_patch', (sgn * vx + 0.25, yy - 0.15), 0.5, 0.4, 0.152, random.uniform(0, 180))
            npc_props.append({'prefab': 'Props/tree_' + 'abc'[k % 3], 'pos': [sgn * vx, 0.1, yy], 'yaw': 0.0})
    postbox(S, PAV_IN + 0.5, -31, 0)

    fr = random.Random(77)
    for k in range(34):                                               # distant houses in two rings
        for rad in (118, 150):
            a = fr.uniform(0, math.tau)
            far_house(S, math.cos(a) * rad + fr.uniform(-6, 6), math.sin(a) * rad + fr.uniform(-6, 6), fr.choice([0, 90, 180, 270]), fr)
    # ---------------------------------------------------------------- distant tree line so the world does not end at a corner
    rr = random.Random(5)
    for i in range(46):
        a = rr.uniform(0, math.tau)
        r = rr.uniform(150, 235)
        tree(S, math.cos(a) * r, math.sin(a) * r, rr.uniform(9, 14), rr.uniform(3.6, 5.0), 500 + i, cards=60, leaf_mat=('leaf_tree_b' if i % 3 == 0 else 'leaf_tree'), leaf_scale=2.6)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    S.export_lights(LIGHTS)
    json.dump({'props': props + npc_props + PROP_OUT}, open(os.path.join(ROOT, 'Assets', 'StreamingAssets', 'world', 'privet_props.json'), 'w'), indent=1)
    S.export_fbx(OUT)


build()
