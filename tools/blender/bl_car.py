"""1990s British family cars: hatchback, saloon and estate bodies lofted from cross-sections, smoothed with a subdivision surface,
with real window panes inset from the paint. Local frame: nose toward +y, wheels on z=0."""
import math
import bpy, bmesh
from mathutils import Vector, Matrix

# station: (y, half_width, z_bottom, z_sill, z_belt, z_roof, cabin?)   roof half-width is derived
def _stations(kind):
    if kind == 'saloon':
        L = 4.50
        return L, [(-2.25, 0.74, 0.30, 0.47, 0.90, 0.90, False), (-2.15, 0.82, 0.28, 0.45, 0.97, 0.97, False),
                   (-1.55, 0.84, 0.26, 0.42, 0.98, 0.98, False), (-0.95, 0.85, 0.25, 0.40, 0.97, 1.40, True),
                   (0.35, 0.85, 0.25, 0.40, 0.96, 1.42, True), (0.95, 0.85, 0.25, 0.40, 0.95, 0.99, False),
                   (1.70, 0.84, 0.25, 0.40, 0.87, 0.87, False), (2.25, 0.80, 0.27, 0.42, 0.78, 0.78, False)]
    if kind == 'estate':
        L = 4.55
        return L, [(-2.27, 0.76, 0.30, 0.46, 1.00, 1.00, False), (-2.17, 0.84, 0.28, 0.44, 1.10, 1.10, False),
                   (-2.00, 0.85, 0.27, 0.42, 1.12, 1.45, True), (-1.0, 0.85, 0.25, 0.40, 1.00, 1.46, True),
                   (0.30, 0.85, 0.25, 0.40, 0.96, 1.44, True), (0.95, 0.85, 0.25, 0.40, 0.95, 0.99, False),
                   (1.70, 0.84, 0.25, 0.40, 0.87, 0.87, False), (2.27, 0.80, 0.27, 0.42, 0.78, 0.78, False)]
    L = 4.15   # hatchback
    return L, [(-2.08, 0.76, 0.30, 0.46, 0.98, 0.98, False), (-1.98, 0.83, 0.28, 0.44, 1.02, 1.02, False),
               (-1.70, 0.84, 0.26, 0.42, 1.00, 1.00, False), (-1.10, 0.85, 0.25, 0.40, 0.97, 1.40, True),
               (0.30, 0.85, 0.25, 0.40, 0.95, 1.42, True), (0.85, 0.85, 0.25, 0.40, 0.94, 0.98, False),
               (1.55, 0.84, 0.25, 0.40, 0.86, 0.86, False), (2.08, 0.79, 0.27, 0.42, 0.77, 0.77, False)]


def _loop(y, w, zb, zs, zbelt, zroof, cabin):
    wt = w - 0.17 if cabin else w * 0.97
    wg = wt + 0.10 if cabin else w * 0.985
    right = [(0, zb), (w * 0.80, zb), (w, zs), (w, zbelt), (wg, zbelt + 0.015), (wt, zroof), (0, zroof)]
    pts = right + [(-x, z) for (x, z) in right[5:0:-1]]          # P0..P6 then P5m..P1m
    return [Vector((x, y, z)) for x, z in pts]


def _body(S, kind, paint, at, rot_z):
    L, st = _stations(kind)
    cage = bmesh.new()
    rows = []
    for (y, w, zb, zs, zbelt, zr, cab) in st:
        rows.append([cage.verts.new(p) for p in _loop(y, w, zb, zs, zbelt, zr, cab)])
    n = len(rows[0])
    crease = cage.edges.layers.float.new('crease_edge')
    glass_idx, paint_idx = 1, 0
    cab = [s[6] for s in st]
    for i in range(len(rows) - 1):
        for j in range(n):
            k = (j + 1) % n
            f = cage.faces.new([rows[i][j], rows[i + 1][j], rows[i + 1][k], rows[i][k]])   # outward normals
            both = cab[i] and cab[i + 1]
            one = cab[i] != cab[i + 1]
            mat = paint_idx
            # profile segments j: 4 and 7 are the side-glass bands, 5 and 6 the roof halves
            if j in (4, 7) and (both or one):
                mat = glass_idx
            elif j in (5, 6) and one:
                mat = glass_idx
            f.material_index = mat
            f.smooth = True
    # crease the lengthwise edges at the lower body, belt and roof edge
    idx = {v: (ri, vi) for ri, r in enumerate(rows) for vi, v in enumerate(r)}
    for e in cage.edges:
        a, b = e.verts
        if a in idx and b in idx and idx[a][1] == idx[b][1] and idx[a][0] != idx[b][0]:
            if idx[a][1] in (1, 3, 5, 7, 9, 11):
                e[crease] = 0.9

    # cap the ends
    for r, want in ((rows[0], -1.0), (rows[-1], 1.0)):
        try:
            f = cage.faces.new(r)
            f.material_index = 0
            f.normal_update()
            if f.normal.y * want < 0:
                f.normal_flip()
        except ValueError:
            pass
    cage.normal_update()

    me = bpy.data.meshes.new('cage')
    cage.to_mesh(me)
    cage.free()
    ob = bpy.data.objects.new('cage', me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new('sub', 'SUBSURF')
    mod.levels = 1
    mod.render_levels = 1
    dg = bpy.context.evaluated_depsgraph_get()
    ev = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bm = bmesh.new()
    bm.from_mesh(ev)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.meshes.remove(me)
    bpy.data.meshes.remove(ev)

    # inset the glass so the pillars / frames stay painted
    glass = [f for f in bm.faces if f.material_index == glass_idx]
    if glass:
        res = bmesh.ops.inset_region(bm, faces=glass, thickness=0.035, depth=-0.012, use_even_offset=True, use_boundary=True)
        for f in res['faces']:
            f.material_index = paint_idx
    S.merge_bmesh(bm, {0: paint, 1: 'car_glass'}, at, rot_z)
    bm.free()
    return L


def car(S, kind='hatch', paint='car_blue', at=(0, 0, 0), rot_z=0.0):
    L = _body(S, kind, paint, at, rot_z)
    S.push(at, rot_z)
    w = 0.85
    ny = L / 2
    # bumpers, grille, lights, plates, mirrors, door shut lines, exhaust, wheels with fake arches
    S.box('car_trim', (0, ny + 0.01, 0.40), (w * 1.9, 0.12, 0.22), 0.04)
    S.box('car_trim', (0, -ny - 0.01, 0.40), (w * 1.9, 0.12, 0.22), 0.04)
    S.box('iron_black', (0, ny - 0.05, 0.60), (0.62, 0.03, 0.12), 0.01)
    for sx in (-1, 1):
        S.box('headlight', (sx * (w - 0.26), ny - 0.04, 0.66), (0.40, 0.04, 0.13), 0.02)
        S.box('taillight', (sx * (w - 0.24), -ny + 0.04, 0.78), (0.36, 0.04, 0.14), 0.02)
        S.box(paint, (sx * (w + 0.05), 0.55, 1.04), (0.14, 0.17, 0.10), 0.03)           # mirror
        S.cylinder('iron_black', (sx * 0.45, -ny - 0.1, 0.32), 0.03, 0.25, 8, axis='y')  # exhaust tip (one per side is fine)
        for yy in (0.95, -0.05, -1.0):                                                    # door shut lines
            S.box('car_trim', (sx * (w + 0.006), yy, 0.72), (0.006, 0.012, 0.52))
        S.box('car_trim', (sx * (w + 0.008), 0.0, 0.84), (0.01, 0.12, 0.018))             # door handle
    S.box('plate_white', (0, -ny - 0.02, 0.60), (0.52, 0.02, 0.11))
    S.box('plate_yellow', (0, ny + 0.02, 0.42), (0.52, 0.02, 0.11))
    for sx in (-1, 1):
        for fy in (ny - 0.78, -ny + 0.78):
            S.cylinder('tyre', (sx * (w - 0.10), fy, 0.31), 0.31, 0.22, 18, axis='x')
            S.cylinder('hubcap', (sx * (w + 0.0), fy, 0.31), 0.18, 0.03, 14, axis='x')
            S.cylinder('tyre', (sx * (w + 0.004), fy, 0.31), 0.36, 0.012, 18, axis='x')   # dark arch behind the wheel
    S.pop()
