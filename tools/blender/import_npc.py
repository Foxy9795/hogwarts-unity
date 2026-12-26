"""Normalise a downloaded character for the game (static pose).
  blender -b -P tools/blender/import_npc.py -- <file.obj|fbx|glb> --name dumbledore [--height 1.85] [--flip]
Result: Assets/Resources/Npcs/<name>.fbx, feet on y=0, centred, facing +Z in Unity, scaled to --height metres, textures embedded.
Check each model's licence/IP; downloaded game rips are for this personal, non-commercial project only."""
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
src = a[0]
name = a[a.index('--name') + 1] if '--name' in a else os.path.splitext(os.path.basename(src))[0].lower().replace(' ', '_')
height = float(a[a.index('--height') + 1]) if '--height' in a else 1.8
flip = '--flip' in a
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
out = os.path.join(ROOT, 'Assets', 'Resources', 'Npcs', name + '.fbx')
bpy.ops.wm.read_factory_settings(use_empty=True)
ext = os.path.splitext(src)[1].lower()
if ext in ('.glb', '.gltf'): bpy.ops.import_scene.gltf(filepath=src)
elif ext == '.fbx': bpy.ops.import_scene.fbx(filepath=src)
elif ext == '.obj': bpy.ops.wm.obj_import(filepath=src)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
root = bpy.data.objects.new('npc_root', None)
bpy.context.scene.collection.objects.link(root)
for o in bpy.data.objects:
    if o is not root and o.parent is None:
        o.parent = root
bpy.context.view_layer.update()
def bounds():
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    return (Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))), Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))))
lo, hi = bounds()
s = height / (hi.z - lo.z)
root.scale = (s, s, s)
if flip:
    root.rotation_euler.z += math.radians(180)
root.rotation_euler.z += math.radians(180)       # Unity's importer turns models 180 degrees about the vertical axis
bpy.context.view_layer.update()
lo, hi = bounds()
root.location += Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
bpy.context.view_layer.update()
bpy.ops.object.select_all(action='SELECT')
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'MESH', 'EMPTY'}, path_mode='COPY', embed_textures=False,
                         apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True,
                         axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False)
print('exported', out, [round(v, 2) for v in (hi - lo)])
