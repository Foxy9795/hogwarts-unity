"""Foliage built from cutout leaf cards over a dark core, so hedges and trees read as dense leaf masses."""
import math, random
from mathutils import Vector


def hedge(S, x0, y0, x1, y1, h=1.0, thick=0.7, density=60.0, size=0.2):
    """Clipped hedge along the segment (x0,y0)-(x1,y1): a boxy dark core wrapped in leaf cards (local coords)."""
    p0, p1 = Vector((x0, y0, 0)), Vector((x1, y1, 0))
    d = p1 - p0
    L = d.length
    if L < 0.05:
        return
    ang = math.degrees(math.atan2(d.y, d.x))
    mid = (p0 + p1) / 2
    S.push((mid.x, mid.y, 0), ang)
    S.noisy_box('hedge_core', (0, 0, h * 0.5 - 0.03), (L - 0.05, thick - 0.1, h - 0.06), cuts=7, noise=0.2)
    S.pop()
    S.decal_h('sign_decal_blob', (mid.x, mid.y), L + 0.35, thick + 0.55, 0.014, ang)      # ambient-occlusion shadow at the hedge foot
    ux = d.normalized()
    uy = Vector((-ux.y, ux.x, 0))
    nrm = lambda v: v.normalized()
    n_top = int(L * thick * density)
    n_side = int(L * h * density)
    n_end = int(thick * h * density)
    for _ in range(n_top):
        a = random.uniform(-L / 2, L / 2)
        b = random.uniform(-thick / 2, thick / 2)
        p = mid + ux * a + uy * b + Vector((0, 0, h + random.uniform(-0.03, 0.04)))
        S.leaf_card('leaf_hedge', p, Vector((0, 0, 1)) + ux * random.uniform(-.5, .5) + uy * random.uniform(-.5, .5), size, shade=Vector((0, 0, 1)) + uy * random.uniform(-.35, .35))
    for sgn in (-1, 1):
        for _ in range(n_side):
            a = random.uniform(-L / 2, L / 2)
            z = random.uniform(0.05, h)
            p = mid + ux * a + uy * (sgn * thick / 2) + Vector((0, 0, z))
            S.leaf_card('leaf_hedge', p, uy * sgn + Vector((0, 0, random.uniform(-.2, .5))) + ux * random.uniform(-.4, .4), size, shade=uy * sgn + Vector((0, 0, 0.35)))
    for sgn in (-1, 1):
        for _ in range(n_end):
            b = random.uniform(-thick / 2, thick / 2)
            z = random.uniform(0.05, h)
            p = mid + ux * (sgn * L / 2) + uy * b + Vector((0, 0, z))
            S.leaf_card('leaf_hedge', p, ux * sgn, size, shade=ux * sgn + Vector((0, 0, 0.3)))


def tree(S, x, y, h=7.5, crown=2.6, seed=0, cards=520, leaf_mat='leaf_tree', leaf_scale=1.0):
    """Street tree: flared trunk, 5 main limbs, secondary twigs, several leaf clusters per limb."""
    rnd = random.Random(seed + int(x * 7 + y * 13))
    trunk_h = h * 0.38
    S.limb('bark_brown_01', (x, y, -0.1), (x + rnd.uniform(-.1, .1), y + rnd.uniform(-.1, .1), trunk_h), 0.34, 0.2, 10)
    # root flare
    for i in range(5):
        a = i * math.tau / 5 + rnd.uniform(-.3, .3)
        S.limb('bark_brown_01', (x + math.cos(a) * 0.55, y + math.sin(a) * 0.55, -0.05), (x + math.cos(a) * 0.15, y + math.sin(a) * 0.15, 0.55), 0.09, 0.14, 6)
    for k in range(rnd.choice((0, 1, 2, 2))):                                        # bracket fungus on the trunk
        a_ = rnd.uniform(0, math.tau)
        zz = rnd.uniform(0.3, 1.3)
        rr = 0.34 - 0.14 * zz / trunk_h + 0.02
        for j in range(rnd.randint(2, 3)):
            S.blob('fungus_bracket', (x + math.cos(a_) * rr, y + math.sin(a_) * rr, zz + j * 0.11), 0.085 - j * 0.014, 1, 0.12, 0.35)
    for k in range(5):                                                                 # moss cushions on the root flare
        a_ = k * math.tau / 5 + rnd.uniform(-0.4, 0.4)
        S.blob('foliage', (x + math.cos(a_) * 0.36, y + math.sin(a_) * 0.36, 0.18), 0.11, 1, 0.2, 0.45)
    top = Vector((x, y, trunk_h))
    cl = []
    crown_c = top + Vector((0, 0, crown * 0.95))
    for i in range(5):
        a = i * math.tau / 5 + rnd.uniform(-.4, .4)
        up = rnd.uniform(0.55, 1.0)
        L = rnd.uniform(1.8, 2.6) * (crown / 2.6)
        end = top + Vector((math.cos(a) * L * 0.7, math.sin(a) * L * 0.7, L * up))
        S.limb('bark_brown_01', top, end, 0.15, 0.06, 6)
        for j in range(3):
            b = a + rnd.uniform(-.8, .8)
            t0 = top.lerp(end, rnd.uniform(0.4, 0.8))
            e2 = t0 + Vector((math.cos(b) * 1.1, math.sin(b) * 1.1, rnd.uniform(0.3, 1.0)))
            S.limb('bark_brown_01', t0, e2, 0.06, 0.025, 5)
            cl.append(e2)
        cl.append(end)
    cl.append(top + Vector((0, 0, crown * 1.25)))
    cl.append(top + Vector((0.4, 0.3, crown * 0.9)))
    cl.append(top + Vector((-0.5, -0.2, crown * 0.95)))
    for c in cl:
        r = crown * rnd.uniform(0.34, 0.50)
        S.blob('foliage', tuple(c), r * 0.74, 2, 0.12, 0.9)         # solid leafy mass under the cards so the crown reads as dense foliage
        for _ in range(cards):
            v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 0.75)))
            if v.length < 1e-3:
                continue
            v = v.normalized() * r * (rnd.random() ** 0.38)
            S.leaf_card(leaf_mat, c + v, v + Vector((0, 0, 0.35)), rnd.uniform(0.14, 0.23) * leaf_scale, shade=(c + v - crown_c) + Vector((0, 0, 0.25 * crown)))
