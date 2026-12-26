"""Imports the AI-generated tabby (Incoming/cat_raw/base.obj, faces -Y), scales it to a 0.46 m sitting cat, decimates to ~40k tris and exports
Assets/Resources/Props/cat_tabby.fbx with material 'cat_gen' (textures: Assets/Art/Textures/cat_gen).  blender -b -P tools/blender/import_cat.py"""
import os, math
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
SRC = os.path.join(ROOT, 'Incoming', 'cat_raw', 'base.obj')
OUT = os.path.join(ROOT, 'Assets', 'Resources', 'Props', 'cat_tabby.fbx')
HEIGHT = 0.46

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=SRC)
ob = next(o for o in bpy.data.objects if o.type == 'MESH')
bpy.context.view_layer.objects.active = ob
ob.name = 'Cat'
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)   # the OBJ importer stores y-up as an object rotation
dec = ob.modifiers.new('dec', 'DECIMATE')
dec.ratio = 0.33
dg = bpy.context.evaluated_depsgraph_get()
ev = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
ob.modifiers.clear()
ob.data = ev
for p in ob.data.polygons:
    p.use_smooth = True
pts = [Vector(c) for c in ob.bound_box]
h = max(p.z for p in pts) - min(p.z for p in pts)
s = HEIGHT / h
cx = (max(p.x for p in pts) + min(p.x for p in pts)) / 2
cy = (max(p.y for p in pts) + min(p.y for p in pts)) / 2
for v in ob.data.vertices:
    v.co = Vector(((v.co.x - cx) * s, (v.co.y - cy) * s, (v.co.z - min(p.z for p in pts)) * s))
ob.data.update()
ob.data.materials.clear()
ob.data.materials.append(bpy.data.materials.new('cat_gen'))
print('cat tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={'MESH'}, path_mode='COPY', embed_textures=False, apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, axis_forward='-Z', axis_up='Y',
                         mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False)
print('exported', OUT)
