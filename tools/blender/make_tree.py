"""Make a game-ready tree from a heavy Poly Haven scan: keep a fraction of the separate leaves (scaled up to compensate), decimate, export FBX.
  blender -b -P tools/blender/make_tree.py -- <model.gltf> --name tree_a --height 8.0 [--keep 0.14] [--scale 1.9] [--ratio 0.22] [--seed 1]
Output: Assets/Resources/Props/<name>.fbx (+ .fbm textures). Textures keep their alpha for cutout leaves."""
import bpy, bmesh, sys, os, random, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
src = a[0]
def opt(k, d, t=float): return t(a[a.index(k) + 1]) if k in a else d
name, height, keep, scale, ratio, seed = opt('--name', 'tree_a', str), opt('--height', 8.0), opt('--keep', 0.14), opt('--scale', 1.9), opt('--ratio', 0.22), opt('--seed', 1, int)
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
out = os.path.join(ROOT, 'Assets', 'Resources', 'Props', name + '.fbx')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
ob = next(o for o in bpy.data.objects if o.type == 'MESH')
me = ob.data
leaf_idx = next(i for i, m in enumerate(me.materials) if 'leaves' in m.name)
bm = bmesh.new(); bm.from_mesh(me)
bm.faces.ensure_lookup_table()
seen = set(); islands = []
for f in bm.faces:
    if f.index in seen: continue
    st = [f]; seen.add(f.index); isl = [f]
    while st:
        c = st.pop()
        for e in c.edges:
            for n in e.link_faces:
                if n.index not in seen:
                    seen.add(n.index); st.append(n); isl.append(n)
    islands.append(isl)
rnd = random.Random(seed)
drop = []
for isl in islands:
    if isl[0].material_index == leaf_idx:
        if rnd.random() > keep:
            drop.extend(isl)
        else:
            vs = {v for f in isl for v in f.verts}
            c = sum((v.co for v in vs), Vector()) / len(vs)
            for v in vs:
                v.co = c + (v.co - c) * scale
bmesh.ops.delete(bm, geom=drop, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.to_mesh(me); bm.free()
bpy.context.view_layer.objects.active = ob
mod = ob.modifiers.new('dec', 'DECIMATE'); mod.ratio = ratio; mod.use_collapse_triangulate = True
dg = bpy.context.evaluated_depsgraph_get()
ev = ob.evaluated_get(dg); nm = bpy.data.meshes.new_from_object(ev)
print('TRIS after thinning+decimate:', sum(len(p.vertices) - 2 for p in nm.polygons))
ob.modifiers.remove(mod); ob.data = nm
# scale to height, base on z=0, Unity 180-degree pre-rotation
pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
s = height / (hi.z - lo.z)
ob.scale = (s, s, s)
ob.rotation_euler.z += math.radians(180 + rnd.uniform(0, 360))
bpy.context.view_layer.update()
pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
ob.location += Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
bpy.context.view_layer.update()
import tempfile
tex = tempfile.mkdtemp(prefix='treetex_')
for img in bpy.data.images:
    if img.size[0] > 0:
        fn = os.path.join(tex, ''.join(ch if ch.isalnum() else '_' for ch in os.path.splitext(img.name)[0]) + '.png')
        try: img.filepath_raw = fn; img.file_format = 'PNG'; img.save()
        except Exception as e: print('img', img.name, e)
bpy.ops.object.select_all(action='SELECT')
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'MESH'}, path_mode='COPY', embed_textures=False, apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False)
print('exported', out, [round(v, 2) for v in (hi - lo)])
