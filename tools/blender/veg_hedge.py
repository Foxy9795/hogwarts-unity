"""Hyper-real clipped privet hedge built from real sprig cards (atlas leaf_hedge2, 4x4 cells, cell 0 = top-left, sprig base at the bottom
centre of each cell, growing up). Drop-in replacement for bl_nature.hedge: hedge2(S, x0, y0, x1, y1, h, thick, density, size) in the
plot's local frame.

Why it looks like a hedge and not a box: the surface is a sum of smooth bulges (so the clipped outline wobbles and the top is uneven),
ends are rounded and tapered, every card grows OUTWARD-and-slightly-up from the surface like new growth, a second darker inner layer
fills the gaps, a woody gappy base shows stems and bare twigs, odd yellow/brown/new-growth sprigs and the occasional ivy sprig break the
colour, and shading normals are bent toward the sky so the mass reads as one soft volume."""
import math, random
from mathutils import Vector

ATLAS = 'leaf_hedge2'
GREEN = (0, 1, 2, 3, 4, 5)
YELLOW = (6, 7)
AUTUMN = (8, 9)
DEAD = (10,)
NEWG = (11,)
DARK = (12, 13)
BARE = (14,)
IVY = (15,)


def _card(S, base, up, side, size, cell, shade):
    """One sprig card: base = attachment point (bottom centre), up = growth direction, side = horizontal axis (local frame)."""
    bm = S.bm(ATLAS, tuple(base))
    uvl = bm.loops.layers.uv.verify()
    cn = bm.faces.layers.float_vector.get('cn') or bm.faces.layers.float_vector.new('cn')
    hs = size * 0.5
    pts = (base - side * hs, base + side * hs, base + side * hs + up * size, base - side * hs + up * size)
    vs = [bm.verts.new(S.xf @ p) for p in pts]
    c, r = cell % 4, cell // 4
    u0, v0, u1, v1 = c / 4 + 0.002, 1 - (r + 1) / 4 + 0.002, (c + 1) / 4 - 0.002, 1 - r / 4 - 0.002
    uvs = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    shw = (S.xf.to_3x3() @ shade).normalized()
    try:
        f = bm.faces.new(vs)
    except ValueError:
        return
    f[cn] = shw
    for l, uv in zip(f.loops, uvs):
        l[uvl].uv = uv


def _pick(rnd, wing):
    r = rnd.random()
    if r < 0.025 + wing:
        return rnd.choice(YELLOW)
    if r < 0.04 + wing:
        return rnd.choice(AUTUMN)
    if r < 0.05:
        return DEAD[0]
    if r < 0.12:
        return NEWG[0]
    if r < 0.15:
        return IVY[0]
    return rnd.choice(GREEN)


def hedge2(S, x0, y0, x1, y1, h=1.0, thick=0.7, density=60.0, size=0.2):
    p0, p1 = Vector((x0, y0, 0)), Vector((x1, y1, 0))
    d = p1 - p0
    L = d.length
    if L < 0.1:
        return
    ux = d.normalized()
    uy = Vector((-ux.y, ux.x, 0))
    mid = (p0 + p1) / 2
    seed = int(abs(mid.x * 131 + mid.y * 71)) % 100003
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, math.tau) for _ in range(6)]
    wing = rnd.choice([0.0, 0.0, 0.02, 0.05])                           # some hedges are a bit more autumnal

    def top_h(a):                                                      # clipped top: slow undulation + a few tufts of new growth
        return h + 0.045 * math.sin(a * 1.7 + ph[0]) + 0.03 * math.sin(a * 4.1 + ph[1]) + (0.05 if math.sin(a * 2.3 + ph[2]) > 0.93 else 0.0)

    def half_t(a, z):                                                  # half thickness: bulges, waist, tapering rounded ends
        end = min(a + L / 2, L / 2 - a)                                 # distance to nearest end
        taper = math.sqrt(max(0.0, min(1.0, end / 0.35))) if end < 0.35 else 1.0
        bulge = 0.08 * math.sin(a * 2.0 + ph[3] + z * 1.3) + 0.05 * math.sin(a * 5.3 + ph[4]) + 0.03 * math.sin(z * 6.0 + ph[5]) + 0.025 * math.sin(a * 11.0 + z * 4.0 + ph[2])
        slope = 0.04 * (1.0 - z / max(h, 0.3))                          # hand-clipped: a little wider at the foot
        return max(0.12, (thick / 2 + bulge + slope) * taper)

    # --- dark inner mass: a lumpy closed shell so no gap ever shows daylight or a flat colour
    n_c = max(10, int(L / 0.26))
    n_z = max(4, int(h / 0.26))
    rings = []
    for iz in range(n_z + 1):
        z = min(h, iz * h / n_z) if iz < n_z else None
        ring = []
        for ia in range(n_c + 1):
            a = -L / 2 + ia * L / n_c
            zz = (z * 0.97) if z is not None else (top_h(a) - 0.07)
            ht = half_t(a, zz) * 0.84
            ring.append((a, zz, ht))
        rings.append(ring)
    for iz in range(n_z):
        for ia in range(n_c):
            a0, a1 = rings[iz][ia], rings[iz][ia + 1]
            b0, b1 = rings[iz + 1][ia], rings[iz + 1][ia + 1]
            for sgn in (1, -1):
                q = [mid + ux * a0[0] + uy * (sgn * a0[2]) + Vector((0, 0, a0[1])), mid + ux * a1[0] + uy * (sgn * a1[2]) + Vector((0, 0, a1[1])),
                     mid + ux * b1[0] + uy * (sgn * b1[2]) + Vector((0, 0, b1[1])), mid + ux * b0[0] + uy * (sgn * b0[2]) + Vector((0, 0, b0[1]))]
                S.poly('hedge_core', [tuple(v) for v in (q if sgn > 0 else q[::-1])])
    top = rings[-1]
    for ia in range(n_c):                                              # rounded top skin: crown in the middle, shoulders dropping at the edges
        a0, a1 = top[ia], top[ia + 1]
        c0 = mid + ux * a0[0] + Vector((0, 0, a0[1] + 0.07))
        c1 = mid + ux * a1[0] + Vector((0, 0, a1[1] + 0.07))
        for sg in (1, -1):
            e0 = mid + ux * a0[0] + uy * (sg * a0[2]) + Vector((0, 0, a0[1]))
            e1 = mid + ux * a1[0] + uy * (sg * a1[2]) + Vector((0, 0, a1[1]))
            q = [e0, e1, c1, c0] if sg > 0 else [c0, c1, e1, e0]
            S.poly('hedge_core', [tuple(v) for v in q])

    # --- sprig layers
    area = 2 * L * h + L * thick + 2 * thick * h
    n_outer = int(area * 260)
    n_inner = int(area * 90)
    for layer in (1, 0):
        count = n_outer if layer else n_inner
        for _ in range(count):
            r = rnd.random() * (L + 2 * thick * 0.5 + 2 * h) * 0 + rnd.random()
            surf = rnd.random()
            if surf < 0.18:                                             # top
                a = rnd.uniform(-L / 2, L / 2)
                s_ = rnd.uniform(-1, 1) * half_t(a, h)
                z = top_h(a) - 0.07 * min(1.0, abs(s_) / max(0.05, half_t(a, h))) ** 2 + 0.02
                nrm = Vector((0, 0, 1))
                base = mid + ux * a + uy * s_ + Vector((0, 0, z))
                ang_ = rnd.uniform(0, math.tau)
                grow = (Vector((math.cos(ang_), math.sin(ang_), 0.0)) + Vector((0, 0, rnd.uniform(0.25, 0.55)))).normalized()   # top cards lie fairly flat
            elif surf < 0.94:                                           # the two long faces
                a = rnd.uniform(-L / 2 + 0.02, L / 2 - 0.02)
                zmax = top_h(a)
                z = rnd.uniform(0.08 if layer else 0.0, zmax)
                sg = 1 if rnd.random() < 0.5 else -1
                ht = half_t(a, z) * (1.0 if layer else 0.8)
                base = mid + ux * a + uy * (sg * ht) + Vector((0, 0, z))
                nrm = uy * sg
                grow = (Vector((0, 0, rnd.uniform(-0.25, 1.0))) + nrm * rnd.uniform(0.25, 0.6) + ux * rnd.uniform(-0.55, 0.55)).normalized()   # overlapping like tiles: face the viewer
            else:                                                       # rounded ends
                sg = 1 if rnd.random() < 0.5 else -1
                a = sg * (L / 2 - 0.04)
                z = rnd.uniform(0.05, top_h(a))
                s_ = rnd.uniform(-1, 1) * half_t(a, z) * 0.9
                base = mid + ux * a + uy * s_ + Vector((0, 0, z))
                nrm = ux * sg
                grow = (Vector((0, 0, rnd.uniform(0.0, 1.0))) + nrm * rnd.uniform(0.2, 0.5) + uy * rnd.uniform(-0.5, 0.5)).normalized()
            if z < 0.22 and layer:
                continue                                                # the foot is bare wood (below)
            side = nrm.cross(grow)
            if side.length < 1e-3:
                side = ux
            side = side.normalized()
            sz = rnd.uniform(0.085, 0.14) * (0.8 if layer else 1.0)
            cell = rnd.choice(DARK) if not layer else _pick(rnd, wing)
            # roll the card around its growth axis a little so cards are not all facing the same way
            roll = rnd.uniform(-0.5, 0.5)
            side = (side * math.cos(roll) + nrm * math.sin(roll)).normalized()
            shade = (nrm * 0.8 + Vector((0, 0, 0.55))).normalized()
            _card(S, base - grow * 0.03, grow, side, sz, cell, shade)

    # --- woody base: (stems removed: they read as stilts)
    for _ in range(int(L * 6)):                                        # bare twigs / dead leaves at the foot
        a = rnd.uniform(-L / 2, L / 2)
        sg = 1 if rnd.random() < 0.5 else -1
        ht = half_t(a, 0.1) * rnd.uniform(0.7, 1.0)
        base = mid + ux * a + uy * (sg * ht) + Vector((0, 0, rnd.uniform(0.03, 0.22)))
        nrm = uy * sg
        grow = (nrm + Vector((0, 0, 0.25))).normalized()
        side = grow.cross(Vector((0, 0, 1))).normalized()
        _card(S, base, grow, side, rnd.uniform(0.12, 0.2), rnd.choice(BARE + DEAD + DARK), (nrm * 0.6 + Vector((0, 0, 0.3))).normalized())
    S.decal_h('sign_decal_blob', (mid.x, mid.y), L + 0.35, thick + 0.55, 0.014, math.degrees(math.atan2(d.y, d.x)))
    S.decal_h('sign_decal_patch', (mid.x + rnd.uniform(-0.2, 0.2) * L, mid.y), rnd.uniform(0.4, 0.9), thick + 0.2, 0.016, math.degrees(math.atan2(d.y, d.x)))
