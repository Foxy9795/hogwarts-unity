"""Inspect + preview a downloaded car model (read-only, writes only the preview PNGs and a JSON report you point it at).
  blender -b -P tools/blender/car_inspect.py -- <model.glb|fbx|obj|dae|blend> <out_prefix> [--engine WORKBENCH|EEVEE] [--views 4]
Prints: object list with tri counts, bounding box (blender units), materials with base colours/textures.
Writes <out_prefix>_sheet.png : a contact sheet of front-3/4, rear-3/4, side, top views (textured)."""
import bpy, sys, os, math, json
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
src, outp = os.path.abspath(args[0]), os.path.abspath(args[1])
engine = args[args.index('--engine') + 1] if '--engine' in args else 'WORKBENCH'
bpy.ops.wm.read_factory_settings(use_empty=True)
ext = os.path.splitext(src)[1].lower()
if ext in ('.glb', '.gltf'):
    bpy.ops.import_scene.gltf(filepath=src)
elif ext == '.fbx':
    bpy.ops.import_scene.fbx(filepath=src)
elif ext == '.obj':
    bpy.ops.wm.obj_import(filepath=src)
elif ext == '.dae':
    bpy.ops.wm.collada_import(filepath=src)
elif ext == '.blend':
    with bpy.data.libraries.load(src, link=False) as (df, dt):
        dt.objects = df.objects
    for o in dt.objects:
        if o is not None:
            bpy.context.scene.collection.objects.link(o)
else:
    raise SystemExit('unsupported ' + ext)
bpy.context.view_layer.update()

if '--keep' in args:                      # only these object names (comma list) are kept; everything else deleted
    keep = set(args[args.index('--keep') + 1].split(','))
    for o in list(bpy.data.objects):
        if o.name not in keep:
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
meshes = [o for o in bpy.data.objects if o.type == 'MESH']


def tris(o):
    me = o.data
    me.calc_loop_triangles()
    return len(me.loop_triangles)


def wbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))), Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))


lo = Vector((1e9, 1e9, 1e9)); hi = Vector((-1e9, -1e9, -1e9))
total = 0
rep = {'objects': [], 'materials': []}
for o in meshes:
    a, b = wbox(o)
    lo = Vector((min(lo.x, a.x), min(lo.y, a.y), min(lo.z, a.z))); hi = Vector((max(hi.x, b.x), max(hi.y, b.y), max(hi.z, b.z)))
    t = tris(o); total += t
    rep['objects'].append((o.name, t, [round(v, 2) for v in (b - a)], [m.name if m else None for m in o.data.materials]))
size = hi - lo
rep['bbox'] = [round(v, 3) for v in size]
rep['tris'] = total
for m in bpy.data.materials:
    info = {'name': m.name}
    if m.use_nodes:
        bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf:
            info['color'] = [round(v, 2) for v in bsdf.inputs['Base Color'].default_value[:3]]
            info['rough'] = round(bsdf.inputs['Roughness'].default_value, 2)
            info['metal'] = round(bsdf.inputs['Metallic'].default_value, 2)
            info['alpha'] = round(bsdf.inputs['Alpha'].default_value, 2)
            link = bsdf.inputs['Base Color'].links
            if link and link[0].from_node.type == 'TEX_IMAGE' and link[0].from_node.image:
                im = link[0].from_node.image
                info['tex'] = '%s %dx%d' % (im.name, im.size[0], im.size[1])
    rep['materials'].append(info)
print('REPORT ' + json.dumps({'bbox': rep['bbox'], 'tris': total, 'nobj': len(meshes), 'nmat': len(rep['materials'])}))
for o in sorted(rep['objects'], key=lambda x: -x[1])[:40]:
    print('  OBJ', o)
for m in rep['materials'][:60]:
    print('  MAT', m)

# ---- render
sc = bpy.context.scene
if engine == 'EEVEE':
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
else:
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.display.shading.studio_light = 'studio.sl'
sc.render.resolution_x, sc.render.resolution_y = 640, 420
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.62, 0.66, 0.72, 1); bg.inputs['Strength'].default_value = 1.0
if engine == 'EEVEE':
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.0; sun.rotation_euler = (math.radians(50), 0, math.radians(35)); sc.collection.objects.link(sun)
# ground
gb = bpy.data.meshes.new('g'); go = bpy.data.objects.new('ground', gb); sc.collection.objects.link(go)
r = max(size) * 3
gb.from_pydata([(-r, -r, lo.z), (r, -r, lo.z), (r, r, lo.z), (-r, r, lo.z)], [], [(0, 1, 2, 3)])
gm = bpy.data.materials.new('gm'); gm.diffuse_color = (0.35, 0.35, 0.36, 1); gb.materials.append(gm)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam)
cam.data.lens = 55; cam.data.clip_start = max(size) * 0.01; cam.data.clip_end = max(size) * 30
sc.camera = cam
ctr = (lo + hi) / 2
dist = max(size.x, size.y, size.z) * 2.2
# the car's long axis is whichever horizontal axis is longer; views are given relative to it
along = Vector((1, 0, 0)) if size.x >= size.y else Vector((0, 1, 0))
across = Vector((0, 1, 0)) if size.x >= size.y else Vector((1, 0, 0))
views = [('front34', along * 0.8 + across * -0.7, 0.28), ('rear34', along * -0.8 + across * 0.7, 0.28),
         ('side', across * -1.0, 0.12), ('top', along * 0.15 + across * -0.15, 1.3)]
files = []
for nm, d, el in views:
    d = d.normalized()
    pos = ctr + (d * math.cos(math.atan(el)) + Vector((0, 0, math.sin(math.atan(el))))) * dist
    cam.location = pos
    cam.rotation_euler = (ctr - pos).to_track_quat('-Z', 'Y').to_euler()
    fn = '%s_%s.png' % (outp, nm)
    sc.render.filepath = fn
    bpy.ops.render.render(write_still=True)
    files.append(fn)
print('VIEWS ' + ';'.join(files))
