"""Audit/preview a character model: import any glb/fbx/obj/stl, print stats and render front/side/face-closeup PNGs (Workbench).
  blender -b -P tools/blender/harry_v2_audit.py -- <model> <out_prefix> [--up z|y] [--rotz deg]
Only reads the model; writes <out_prefix>_front.png / _side.png / _face.png and prints a STATS line."""
import bpy, sys, os, math
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
src, prefix = a[0], a[1]
rotz = float(a[a.index('--rotz') + 1]) if '--rotz' in a else 0.0
os.makedirs(os.path.dirname(prefix), exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
ext = os.path.splitext(src)[1].lower()
if ext in ('.glb', '.gltf'):
    bpy.ops.import_scene.gltf(filepath=src)
elif ext == '.fbx':
    bpy.ops.import_scene.fbx(filepath=src)
elif ext == '.obj':
    bpy.ops.wm.obj_import(filepath=src)
elif ext == '.stl':
    bpy.ops.wm.stl_import(filepath=src)
bpy.context.view_layer.update()
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE']
dg = bpy.context.evaluated_depsgraph_get()


def bounds():
    pts = []
    for o in meshes:
        ev = o.evaluated_get(dg)
        for c in ev.bound_box:
            pts.append(o.matrix_world @ Vector(c))
    return (Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
            Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))))


lo, hi = bounds()
# tri counts + materials
tris = 0
for o in meshes:
    tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
size = hi - lo
print('STATS', os.path.basename(src), 'meshes', len(meshes), 'rigs', len(rigs), 'bones', sum(len(r.data.bones) for r in rigs), 'tris', tris,
      'size', tuple(round(v, 3) for v in size))
for o in meshes:
    print('  MESH', o.name, 'tris', sum(len(p.vertices) - 2 for p in o.data.polygons), 'mats', [m.name if m else None for m in o.data.materials][:6],
          'vgroups', len(o.vertex_groups), 'uv', len(o.data.uv_layers))
if rigs:
    print('  BONES', [b.name for b in rigs[0].data.bones][:40])

# the tallest axis is "up"
axis = max(range(3), key=lambda i: size[i])
if '--up' in a:
    axis = 'xyz'.index(a[a.index('--up') + 1])
if axis != 2:
    # rotate scene root so that axis becomes Z
    root = bpy.data.objects.new('r', None)
    bpy.context.scene.collection.objects.link(root)
    for o in bpy.data.objects:
        if o is not root and o.parent is None:
            o.parent = root
    root.rotation_euler.x = math.radians(90) if axis == 1 else 0
    root.rotation_euler.y = math.radians(90) if axis == 0 else 0
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = bounds()
    size = hi - lo
if rotz:
    root = bpy.data.objects.new('r2', None)
    bpy.context.scene.collection.objects.link(root)
    for o in bpy.data.objects:
        if o is not root and o.parent is None:
            o.parent = root
    root.rotation_euler.z = math.radians(rotz)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = bounds()
    size = hi - lo
H = size.z
ctr = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))

sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'TEXTURE'
sc.display.shading.show_backface_culling = False
sc.render.resolution_x, sc.render.resolution_y = 700, 900
sc.world = bpy.data.worlds.new('w')
sc.world.color = (0.55, 0.6, 0.65)


def shot(name, pos, target, lens, w=700, h=900):
    sc.render.resolution_x, sc.render.resolution_y = w, h
    cam = bpy.data.objects.new('cam_' + name, bpy.data.cameras.new('cam_' + name))
    sc.collection.objects.link(cam)
    cam.location = pos
    cam.rotation_euler = (target - pos).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    cam.data.clip_end = 1000
    sc.camera = cam
    sc.render.filepath = prefix + '_' + name + '.png'
    bpy.ops.render.render(write_still=True)


d = H * 2.6
for name, dirv in (('front', Vector((0, -1, 0))), ('side', Vector((1, 0, 0))), ('back', Vector((0, 1, 0)))):
    t = ctr + Vector((0, 0, H * 0.5))
    shot(name, t + dirv * d, t, 50, 500, 700)
hd = ctr + Vector((0, 0, H * 0.88))
shot('face', hd + Vector((0, -1, 0)) * H * 1.5, hd, 85, 700, 700)
shot('face3q', hd + Vector((0.7, -0.7, 0.05)) * H * 1.5, hd, 85, 700, 700)
