"""Convert a downloaded glTF prop to Assets/Resources/Props/<name>.fbx at a real-world height, base on z=0, centred, transforms baked.
  blender -b -P tools/blender/prop_convert.py -- model.gltf name height_m"""
import os, sys
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
src, name, height = sys.argv[sys.argv.index('--') + 1:][:3]
height = float(height)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in meshes:
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
for o in [o for o in bpy.data.objects if o.type != 'MESH']:
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
for o in meshes:
    o.select_set(True); bpy.context.view_layer.objects.active = o
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
pts = [Vector(c) for o in meshes for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
s = height / max(1e-6, hi.z - lo.z)
for o in meshes:
    for v in o.data.vertices:
        v.co = Vector(((v.co.x - (lo.x + hi.x) / 2) * s, (v.co.y - (lo.y + hi.y) / 2) * s, (v.co.z - lo.z) * s))
    o.data.update()
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
import tempfile
tex = tempfile.mkdtemp(prefix='proptex_')
for img in bpy.data.images:
    if img.size[0] > 0 and img.type == 'IMAGE':
        fn = os.path.join(tex, ''.join(c if c.isalnum() else '_' for c in os.path.splitext(img.name)[0]) + '.png')
        try:
            img.filepath_raw = fn; img.file_format = 'PNG'; img.save()
        except Exception as e:
            print('img', e)
bpy.ops.object.select_all(action='SELECT')
out = os.path.join(ROOT, 'Assets', 'Resources', 'Props', name + '.fbx')
bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'MESH'}, path_mode='COPY', embed_textures=False, apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False)
print('PROP', name, 'tris', tris)
