"""Report what a downloaded model contains: blender -b -P tools/blender/inspect_model.py -- file"""
import bpy, sys, os
src = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
ext = os.path.splitext(src)[1].lower()
if ext in ('.glb', '.gltf'): bpy.ops.import_scene.gltf(filepath=src)
elif ext == '.fbx': bpy.ops.import_scene.fbx(filepath=src)
elif ext == '.obj': bpy.ops.wm.obj_import(filepath=src)
elif ext == '.stl': bpy.ops.wm.stl_import(filepath=src)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
from mathutils import Vector
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
if pts:
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    dims = tuple(round(v, 2) for v in (hi - lo))
else: dims = None
tris = sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons)
mats = set(m.name for o in meshes for m in o.data.materials if m)
imgs = [(i.name, i.size[0], i.size[1]) for i in bpy.data.images if i.size[0] > 0]
bones = sum(len(a.data.bones) for a in arms)
print('INSPECT', os.path.basename(src), '| meshes', len(meshes), '| tris', tris, '| dims(xyz)', dims, '| armatures', len(arms), 'bones', bones,
      '| actions', [a.name for a in bpy.data.actions][:6], '| materials', len(mats), '| images', imgs[:4])
if bones:
    print('BONES', [b.name for a in arms for b in a.data.bones][:14])
