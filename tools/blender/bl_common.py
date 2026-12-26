"""Shared Blender helpers: accumulate geometry per material, world-scale UVs, FBX export.
Blender axes: x east, y north, z up. Exported FBX imports into Unity as x east, y up, z north, 1 unit = 1 m.
Material names here MUST match a texture folder or a plain material defined in Assets/Editor/HogwartsMaterials.cs."""
import math, os, random
import bpy, bmesh
from mathutils import Matrix, Vector

CHUNK = 40.0  # split output meshes into chunks of this size (metres) along x/y so Unity can cull them


AGE_WARP = True


def age_warp(p):
    """Smooth, position-based displacement (metres): nothing built in 1960 is dead straight. Continuous in x,y,z so shared vertices
    and decals stay welded. Walls lean and bulge by a few cm, roofs sag, paving heaves slightly; the phase drifts along the street so
    neighbouring houses lean differently."""
    x, y, z = p.x, p.y, p.z
    f1 = math.sin(0.047 * x + 0.031 * y + 1.3)
    f2 = math.sin(0.061 * y - 0.043 * x + 4.1)
    f3 = math.sin(0.9 * x + 1.1 * y + 2.0)
    f4 = math.sin(1.3 * x - 0.7 * y + 0.4)
    f5 = math.sin(0.37 * x + 0.23 * y + 0.9)
    dx = 0.0032 * z * f1 + 0.007 * f3 * min(1.0, z / 2.0) + 0.004 * f5
    dy = 0.0032 * z * f2 + 0.007 * f4 * min(1.0, z / 2.0) + 0.004 * f1
    dz = 0.0
    if z > 4.4:                                                    # roof planes: sag between rafters and a soft ridge dip
        dz += 0.016 * math.sin(0.55 * x + 0.8 * y) + 0.010 * math.sin(1.9 * x + 0.6 * y + 1.0)
    if z < 0.35:                                                   # pavements and verges heave a little
        dz += 0.007 * math.sin(0.8 * x + 1.9 * y) + 0.005 * math.sin(2.3 * x - 1.1 * y + 0.6)
    return Vector((dx, dy, dz))


class Scene:
    def __init__(self, name):
        self.name = name
        self.bms = {}          # (material, cx, cy) -> bmesh
        self.xf = Matrix.Identity(4)
        self._stack = []
        self.lights = []
        random.seed(7)

    # ---- transform stack -------------------------------------------------
    def push(self, loc=(0, 0, 0), rot_z=0.0):
        self._stack.append(self.xf.copy())
        self.xf = self.xf @ Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rot_z), 4, 'Z')

    def pop(self):
        self.xf = self._stack.pop()

    # ---- bmesh access ------------------------------------------------------
    def bm(self, mat, at):
        p = self.xf @ Vector(at)
        key = (mat, int(math.floor(p.x / CHUNK)), int(math.floor(p.y / CHUNK)))
        if key not in self.bms:
            self.bms[key] = bmesh.new()
        return self.bms[key]

    # ---- primitives ---------------------------------------------------------
    def box(self, mat, c, size, bevel=0.0, rot_z=0.0):
        """Axis-aligned box centred at c (local coords) with size (x,y,z), optional bevel and extra yaw."""
        bm = self.bm(mat, c)
        res = bmesh.ops.create_cube(bm, size=1.0)
        verts = res['verts']
        m = self.xf @ Matrix.Translation(c) @ Matrix.Rotation(math.radians(rot_z), 4, 'Z') @ \
            Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        bmesh.ops.transform(bm, matrix=m, verts=verts)
        if bevel > 0:
            edges = list({e for v in verts for e in v.link_edges})
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect='EDGES')
        return verts

    def poly(self, mat, pts):
        """Single polygon from local-coordinate points (counter-clockwise seen from the visible side)."""
        bm = self.bm(mat, pts[0])
        vs = [bm.verts.new(self.xf @ Vector(p)) for p in pts]
        try:
            bm.faces.new(vs)
        except ValueError:
            pass

    def quad_strip(self, mat, loop_a, loop_b):
        """Close two same-length point loops with quads (a 'skirt' between them)."""
        n = len(loop_a)
        for i in range(n):
            j = (i + 1) % n
            self.poly(mat, [loop_a[i], loop_a[j], loop_b[j], loop_b[i]])

    def decal_v(self, mat, a, b, z0, z1, off, out_dir):
        """Vertical weathering decal along the local segment a->b, z0..z1, pushed `off` metres out of the wall toward out_dir (local x,y)."""
        a, b, od = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0)), Vector((out_dir[0], out_dir[1], 0))
        d = b - a
        if d.length < 1e-4:
            return
        nv = Vector((d.y, -d.x, 0)).normalized()
        if nv.dot(od) < 0:
            a, b = b, a
            nv = -nv
        a, b = a + nv * off, b + nv * off
        self.poly(mat, [(a.x, a.y, z0), (b.x, b.y, z0), (b.x, b.y, z1), (a.x, a.y, z1)])

    def decal_h(self, mat, c, sx, sy, z, rot=0.0):
        """Flat weathering decal (moss patch) lying up at height z, centred c, size sx x sy, rotated rot degrees."""
        r = math.radians(rot)
        co, si = math.cos(r), math.sin(r)
        pts = []
        for (x, y) in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)):
            pts.append((c[0] + x * co - y * si, c[1] + x * si + y * co, z))
        self.poly(mat, pts)

    def cylinder(self, mat, c, radius, height, segs=12, taper=1.0, axis='z'):
        """Cylinder/cone centred on c along axis 'z' (up, base at c), 'x' or 'y' (centred on c)."""
        bm = self.bm(mat, c)
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=radius, radius2=radius * taper, depth=height)
        if axis == 'z':
            m = Matrix.Translation(c) @ Matrix.Translation((0, 0, height / 2))
        elif axis == 'x':
            m = Matrix.Translation(c) @ Matrix.Rotation(math.radians(90), 4, 'Y')
        else:
            m = Matrix.Translation(c) @ Matrix.Rotation(math.radians(90), 4, 'X')
        bmesh.ops.transform(bm, matrix=self.xf @ m, verts=res['verts'])
        self._smooth_sides(bm, res['verts'], segs)

    def _smooth_sides(self, bm, verts, segs):
        vs = set(verts)
        for f in bm.faces:
            if f.verts[0] in vs and len(f.verts) != segs:      # side quads smooth, end caps flat
                f.smooth = True

    def limb(self, mat, p0, p1, r0, r1, segs=8):
        """Tapered cylinder from point p0 to p1 (local coords), radii r0 -> r1."""
        a, b = Vector(p0), Vector(p1)
        d = b - a
        L = d.length
        if L < 1e-5:
            return
        bm = self.bm(mat, p0)
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r0, radius2=r1, depth=L)
        q = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        m = self.xf @ Matrix.Translation((a + b) / 2) @ q
        bmesh.ops.transform(bm, matrix=m, verts=res['verts'])
        self._smooth_sides(bm, res['verts'], segs)

    def leaf_card(self, mat, center, normal, size, cell=None, shade=None):
        """Camera-agnostic cutout leaf: a quad facing roughly along `normal`, UV from a 4x4 leaf atlas cell."""
        n = Vector(normal).normalized()
        t = n.cross(Vector((0, 0, 1)))
        if t.length < 1e-3:
            t = Vector((1, 0, 0))
        t.normalize()
        b = n.cross(t)
        rot = random.uniform(0, math.tau)
        t, b = t * math.cos(rot) + b * math.sin(rot), b * math.cos(rot) - t * math.sin(rot)
        h = size / 2
        c = Vector(center)
        bm = self.bm(mat, center)
        uvl = bm.loops.layers.uv.verify()
        cn = bm.faces.layers.float_vector.get('cn') or bm.faces.layers.float_vector.new('cn')
        vs = [bm.verts.new(self.xf @ (c + t * x + b * y)) for x, y in ((-h, -h), (h, -h), (h, h), (-h, h))]
        try:
            f = bm.faces.new(vs)
        except ValueError:
            return
        sh = Vector(shade) if shade is not None else n
        shw = (self.xf.to_3x3() @ sh) if sh.length > 1e-6 else (self.xf.to_3x3() @ n)       # shading normal must follow the plot rotation like the vertices do
        f[cn] = shw.normalized()
        cell = random.randrange(16) if cell is None else cell
        u0, v0 = (cell % 4) / 4.0, (cell // 4) / 4.0
        for l, (du, dv) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            l[uvl].uv = (u0 + du / 4.0, v0 + dv / 4.0)
        if mat == 'leaf_hedge':                       # real back face with the same shading normal: no flipped-normal black flecks on single-sided leaves
            try:
                f2 = bm.faces.new(list(reversed(vs)))
            except ValueError:
                return
            f2[cn] = f[cn]
            for l, (du, dv) in zip(f2.loops, ((0, 1), (1, 1), (1, 0), (0, 0))):
                l[uvl].uv = (u0 + du / 4.0, v0 + (1 - dv) / 4.0 if False else v0 + dv / 4.0)

    def tuft(self, mat, pos, size):
        """Grass tuft: two crossing vertical quads from the atlas, shaded with an upward normal."""
        cell = random.randrange(16)
        ang = random.uniform(0, math.pi)
        c = Vector(pos)
        bm = self.bm(mat, pos)
        uvl = bm.loops.layers.uv.verify()
        cn = bm.faces.layers.float_vector.get('cn') or bm.faces.layers.float_vector.new('cn')
        u0, v0 = (cell % 4) / 4.0, (cell // 4) / 4.0
        for k in range(2):
            a = ang + k * math.pi / 2
            d = Vector((math.cos(a), math.sin(a), 0)) * size * 0.5
            pts = [c - d, c + d, c + d + Vector((0, 0, size)), c - d + Vector((0, 0, size))]
            vs = [bm.verts.new(self.xf @ p) for p in pts]
            try:
                f = bm.faces.new(vs)
            except ValueError:
                continue
            f[cn] = Vector((0, 0, 1))
            for l, (du, dv) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                l[uvl].uv = (u0 + du / 4.0, v0 + (dv * 0.98) / 4.0)

    def merge_bmesh(self, src, matmap, at=(0, 0, 0), rot_z=0.0):
        """Copy faces of an external bmesh into the per-material chunks. matmap: material_index -> material name."""
        m = self.xf @ Matrix.Translation(at) @ Matrix.Rotation(math.radians(rot_z), 4, 'Z')
        for f in src.faces:
            mat = matmap.get(f.material_index, matmap[0])
            bm = self.bm(mat, at)
            vs = [bm.verts.new(m @ v.co) for v in f.verts]
            try:
                nf = bm.faces.new(vs)
                nf.smooth = f.smooth
            except ValueError:
                pass

    def light(self, pos, color=(1.0, 0.8, 0.5), intensity=10.0, range_=12.0, kind='point', direction=(0, 0, -1), angle=90.0):
        p = self.xf @ Vector(pos)
        d = self.xf.to_3x3() @ Vector(direction)
        # Blender (x, y, z-up) -> Unity (x, z, y)
        self.lights.append(dict(kind=kind, pos=[p.x, p.z, p.y], dir=[d.x, d.z, d.y], color=list(color),
                                intensity=intensity, range=range_, angle=angle))

    def blob(self, mat, c, radius, subdiv=2, noise=0.25, squash=1.0):
        """Noisy ico-sphere for hedges / foliage."""
        bm = self.bm(mat, c)
        res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
        for v in res['verts']:
            k = 1.0 + random.uniform(-noise, noise)
            v.co *= k
            v.co.z *= squash
        bmesh.ops.transform(bm, matrix=self.xf @ Matrix.Translation(c), verts=res['verts'])
        for f in bm.faces:
            f.smooth = True

    def noisy_box(self, mat, c, size, cuts=6, noise=0.05):
        """Hedge-like box: subdivided cube with jittered, slightly rounded vertices."""
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.subdivide_edges(tmp, edges=tmp.edges[:], cuts=cuts, use_grid_fill=True)
        rad = 0.17                                                    # corner radius in unit-cube space: a clipped, rounded-edge hedge
        for v in tmp.verts:
            q = Vector((max(-0.5 + rad, min(0.5 - rad, v.co.x)), max(-0.5 + rad, min(0.5 - rad, v.co.y)), max(-0.5 + rad, min(0.5 - rad, v.co.z))))
            d = v.co - q
            if d.length > 1e-6:
                v.co = q + d.normalized() * rad
            v.co.x += random.uniform(-noise, noise) * 0.2
            v.co.y += random.uniform(-noise, noise) * 0.2
            v.co.z += random.uniform(-noise, noise) * 0.2
        m = self.xf @ Matrix.Translation(c) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        bm = self.bm(mat, c)
        vmap = {v: bm.verts.new(m @ v.co) for v in tmp.verts}
        for f in tmp.faces:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.smooth = True
        tmp.free()

    # ---- build wall with openings ---------------------------------------------
    def wall(self, mat, x0, x1, y, z0, z1, thick, openings=(), axis='x', bevel=0.0):
        """A wall of boxes with rectangular openings. Along local x (axis='x', thickness in y centred on y)
        or along local y (axis='y', thickness in x centred on y arg used as x). openings: (a0, a1, b0, b1) along-axis and height."""
        cuts = sorted({x0, x1} | {o[0] for o in openings} | {o[1] for o in openings})
        for a, b in zip(cuts[:-1], cuts[1:]):
            mid = 0.5 * (a + b)
            holes = sorted((o[2], o[3]) for o in openings if o[0] <= mid <= o[1])
            spans, z = [], z0
            for (h0, h1) in holes:
                if h0 > z:
                    spans.append((z, min(h0, z1)))
                z = max(z, h1)
            if z < z1:
                spans.append((z, z1))
            for (za, zb) in spans:
                if zb - za <= 1e-4:
                    continue
                if axis == 'x':
                    self.box(mat, ((a + b) / 2, y, (za + zb) / 2), (b - a, thick, zb - za), bevel)
                else:
                    self.box(mat, (y, (a + b) / 2, (za + zb) / 2), (thick, b - a, zb - za), bevel)

    # ---- finish ------------------------------------------------------------------
    def build_objects(self):
        """Compute world-scale UVs (1 UV unit = 1 metre) and create Blender mesh objects."""
        objs = []
        up = Vector((0, 0, 1))
        for (mat, cx, cy), bm in self.bms.items():
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            bm.normal_update()
            uvl = bm.loops.layers.uv.verify()
            if mat.startswith('leaf_'):
                for f in bm.faces:
                    f.smooth = True
                continue_build = True
            elif mat.startswith('sign_'):
                for f in bm.faces:
                    n = f.normal
                    t = up.cross(n)
                    if t.length < 1e-4:
                        if mat.startswith('sign_decal'):                 # flat decals: project from above, 0..1 over the face
                            xs = [l.vert.co.x for l in f.loops]
                            ys = [l.vert.co.y for l in f.loops]
                            for l in f.loops:
                                l[uvl].uv = ((l.vert.co.x - min(xs)) / max(1e-6, max(xs) - min(xs)), (l.vert.co.y - min(ys)) / max(1e-6, max(ys) - min(ys)))
                            continue
                        for l in f.loops:
                            l[uvl].uv = (0.5, 0.5)
                        continue
                    t.normalize()
                    us = [l.vert.co.dot(t) for l in f.loops]
                    vs = [l.vert.co.z for l in f.loops]
                    for l, u, v in zip(f.loops, us, vs):
                        l[uvl].uv = ((u - min(us)) / max(1e-6, max(us) - min(us)), (v - min(vs)) / max(1e-6, max(vs) - min(vs)))
                continue_build = True
            else:
                continue_build = False
            for f in ([] if continue_build else bm.faces):
                n = f.normal
                t = n.cross(up)
                if t.length < 1e-4:
                    t = Vector((1, 0, 0))
                t.normalize()
                b = n.cross(t).normalized()
                cen = f.calc_center_median()
                ox, oy = self.uv_offset(cen)
                for l in f.loops:
                    p = l.vert.co
                    l[uvl].uv = (p.dot(t) + ox, p.dot(b) + oy)
            if AGE_WARP and not mat.startswith('leaf_'):
                for v in bm.verts:
                    v.co += age_warp(v.co)
            me = bpy.data.meshes.new(f'{self.name}_{mat}_{cx}_{cy}')
            cnl = bm.faces.layers.float_vector.get('cn')
            vecs = [(-f[cnl][0], -f[cnl][1], f[cnl][2]) for f in bm.faces] if (cnl and mat.startswith('leaf_')) else None
            # Unity's FBX importer turns Blender 180 degrees about the vertical axis; pre-rotate so Unity coordinates equal the authored ones
            bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.pi, 4, 'Z'), verts=bm.verts)
            bm.to_mesh(me)
            bm.free()
            if vecs:
                nor = []
                for poly, v in zip(me.polygons, vecs):
                    vv = Vector(v)
                    vv = vv.normalized() if vv.length > 1e-4 else Vector(poly.normal)
                    nor.extend([vv] * poly.loop_total)
                me.normals_split_custom_set(nor)
            ob = bpy.data.objects.new(f'{self.name}_{mat}_{cx}_{cy}', me)
            m = bpy.data.materials.get(mat) or bpy.data.materials.new(mat)
            me.materials.append(m)
            bpy.context.scene.collection.objects.link(ob)
            objs.append(ob)
        self.bms = {}
        return objs

    def uv_offset(self, c):
        """Per-plot random UV shift (metres) so neighbouring houses do not repeat the same brick pattern."""
        cell = (1 if c.x > 0 else 0, math.floor((c.y + 1.5) / 15.0))
        r = random.Random(hash(cell) & 0xFFFF)
        return r.uniform(0, 7), r.uniform(0, 7)

    def export_lights(self, path):
        import json
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump({'lights': self.lights}, open(path, 'w'), indent=1)
        print('lights', len(self.lights), path)

    def export_fbx(self, path):
        for o in list(bpy.data.objects):
            if o.type != 'MESH':
                bpy.data.objects.remove(o, do_unlink=True)
        self.build_objects()
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'},
                                 apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
                                 bake_space_transform=True, axis_forward='-Z', axis_up='Y',
                                 mesh_smooth_type='FACE', add_leaf_bones=False, path_mode='STRIP')
        print('exported', path, len(bpy.data.objects), 'objects')


def reset_blender():
    bpy.ops.wm.read_factory_settings(use_empty=True)
