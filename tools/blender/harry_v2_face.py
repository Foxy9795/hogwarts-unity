"""HarryV2 face parts: eyes (own mesh with cornea bulge, equidistant gaze-axis UVs), eyelashes, eyebrows (MakeHuman CC0 cards), lightning scar.
   import harry_v2_face as hf"""
import os, sys, math
import bpy, bmesh
from mathutils import Vector, Matrix

from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.locationservice import LocationService

DATA = LocationService.get_user_data()


def asset(*parts):
    p = os.path.join(DATA, *parts)
    if not os.path.exists(p):
        raise FileNotFoundError(p)
    return p


def group_points(ob, name, weight=0.01):
    gi = ob.vertex_groups[name].index
    return [Vector(v.co) for v in ob.data.vertices if any(g.group == gi and g.weight > weight for g in v.groups)]


def skin_to_bone(ob, rig, bone='head'):
    """100% weight on one bone + armature modifier (parent = rig, identity)."""
    for g in list(ob.vertex_groups):
        ob.vertex_groups.remove(g)
    vg = ob.vertex_groups.new(name=bone)
    vg.add([v.index for v in ob.data.vertices], 1.0, 'REPLACE')
    ob.parent = rig
    ob.matrix_parent_inverse = rig.matrix_world.inverted()
    for m in list(ob.modifiers):
        ob.modifiers.remove(m)
    mod = ob.modifiers.new('Armature', 'ARMATURE')
    mod.object = rig


def eye_info(body):
    """Centre/radius of each eyeball from MakeHuman's helper eye geometry (before masking)."""
    out = {}
    for side in ('l', 'r'):
        pts = group_points(body, 'helper-%s-eye' % side)
        c = sum(pts, Vector()) / len(pts)
        rad = (max(p.y for p in pts) - min(p.y for p in pts) + max(p.z for p in pts) - min(p.z for p in pts)) / 4.0
        out[side] = (body.matrix_world @ c, rad)
    return out


def make_eyes(body, rig, material, radius_scale=0.97, iris_deg=25.0, cornea_mm=1.6, look=(0.0, -1.0, 0.0), segs=64, rings=48):
    """One mesh object 'Harry_Eyes' holding both eyeballs. UV = equidistant projection around the gaze axis (see harry_v2_tex.make_eye).
    Vertices inside the iris angle are pushed out into a cornea bulge so reflections bend like on a wet eye."""
    info = eye_info(body)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    gaze = Vector(look).normalized()
    # orthonormal frame with the gaze axis as the pole
    up = Vector((0, 0, 1))
    right = gaze.cross(up).normalized()
    up = right.cross(gaze).normalized()
    for side in ('l', 'r'):
        c, rad = info[side]
        R = rad * radius_scale
        verts = []
        # pole ring construction: theta from gaze axis 0..pi, phi around it
        for i in range(rings + 1):
            th = math.pi * i / rings
            row = []
            for j in range(segs if 0 < i < rings else 1):
                ph = 2 * math.pi * j / segs
                dirv = gaze * math.cos(th) + (right * math.cos(ph) + up * math.sin(ph)) * math.sin(th)
                row.append(dirv)
            verts.append(row)
        # build bmesh
        vs = []
        for i, row in enumerate(verts):
            th = math.pi * i / rings
            vr = []
            for dirv in row:
                rr = R
                deg = math.degrees(th)
                if deg < iris_deg + 3.0:           # cornea bulge: smooth bump, 1.6 mm at the pole
                    t = max(0.0, 1.0 - deg / (iris_deg + 3.0))
                    rr = R + cornea_mm * 1e-3 * (t * t * (3 - 2 * t))
                vr.append(bm.verts.new(c + dirv * rr))
            vs.append(vr)
        for i in range(rings):
            a, b = vs[i], vs[i + 1]
            na, nb = len(a), len(b)
            if na == 1:
                for j in range(nb):
                    f = bm.faces.new((a[0], b[(j + 1) % nb], b[j]))
            elif nb == 1:
                for j in range(na):
                    f = bm.faces.new((a[j], a[(j + 1) % na], b[0]))
            else:
                for j in range(na):
                    f = bm.faces.new((a[j], a[(j + 1) % na], b[(j + 1) % nb], b[j]))
    bm.normal_update()
    # outward-facing check + UVs
    for f in bm.faces:
        n = f.calc_center_median()
        side_c = info['l'][0] if n.x > 0 else info['r'][0]
        if f.normal.dot(n - side_c) < 0:
            f.normal_flip()
    for f in bm.faces:
        f.smooth = True
        side_c = info['l'][0] if f.calc_center_median().x > 0 else info['r'][0]
        for l in f.loops:
            d = (l.vert.co - side_c).normalized()
            cth = max(-1.0, min(1.0, d.dot(gaze)))
            th = math.acos(cth)
            t = d - gaze * cth
            if t.length > 1e-6:
                t.normalize()
            r = min(1.0, th / (math.pi / 2)) * 0.5      # equidistant: 90 degrees from the gaze axis = texture radius 0.5
            l[uvl].uv = (0.5 + r * t.x, 0.5 + r * t.z)
    me = bpy.data.meshes.new('Harry_Eyes')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    ob = bpy.data.objects.new('Harry_Eyes', me)
    bpy.context.scene.collection.objects.link(ob)
    skin_to_bone(ob, rig, 'head')
    return ob


def add_asset(body, rig, kind, folder, name, material=None):
    """Fit a MakeHuman eyebrow/eyelash/hair/clothes asset onto the basemesh; returns the new object."""
    sub = {'Eyebrows': 'eyebrows', 'Eyelashes': 'eyelashes', 'Hair': 'hair', 'Clothes': 'clothes', 'Eyes': 'eyes'}[kind]
    path = asset(sub, folder, name + '.mhclo')
    obj = HumanService.add_mhclo_asset(path, body, asset_type=kind, subdiv_levels=0, material_type='MAKESKIN')
    return obj
