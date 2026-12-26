"""Textured preview of any model: blender -b -P tools/blender/shot_model.py -- file out.png [az_deg] [elev_deg] [dist_mult] [zfocus 0..1]"""
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
src, out = a[0], a[1]
az = float(a[2]) if len(a) > 2 else 0.0
el = float(a[3]) if len(a) > 3 else 5.0
dm = float(a[4]) if len(a) > 4 else 1.0
zf = float(a[5]) if len(a) > 5 else 0.5
bpy.ops.wm.read_factory_settings(use_empty=True)
ext = os.path.splitext(src)[1].lower()
if ext in ('.glb', '.gltf'): bpy.ops.import_scene.gltf(filepath=src)
elif ext == '.fbx': bpy.ops.import_scene.fbx(filepath=src)
elif ext == '.obj': bpy.ops.wm.obj_import(filepath=src)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
c = (lo + hi) / 2; c.z = lo.z + (hi.z - lo.z) * zf
size = max(hi.z - lo.z, 0.001)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x, sc.render.resolution_y = 700, 900
sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.55, 0.6, 0.65)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam)
cam.data.lens = 60; cam.data.clip_end = 10000
d = size * 2.3 * dm
r = math.radians
cam.location = c + Vector((math.sin(r(az)) * math.cos(r(el)), -math.cos(r(az)) * math.cos(r(el)), math.sin(r(el)))) * d
cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.camera = cam; sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print('SHOT', out)
