"""Workbench contact-sheet preview of one or more GLB/OBJ/FBX models (untrusted downloads are only IMPORTED, never executed).
blender -b -P tools/blender/cat_preview.py -- <out_dir> <model1> [<model2> ...]
Writes <out_dir>/<modelname>_sheet.png (4 azimuths, textured, studio light) and prints bbox / tri counts."""
import sys, os, math
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0])
MODELS = [os.path.abspath(a) for a in argv[1:]]
os.makedirs(OUT, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def do_import(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in ('.glb', '.gltf'):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == '.obj':
        bpy.ops.wm.obj_import(filepath=path)
    elif ext == '.fbx':
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == '.blend':
        raise RuntimeError('blend not supported here')


def bounds(objs):
    mn = Vector((1e9, 1e9, 1e9)); mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector((min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)))
            mx = Vector((max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)))
    return mn, mx


def render_model(path):
    reset()
    do_import(path)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    tris = 0
    for o in meshes:
        tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
    mn, mx = bounds(meshes)
    size = mx - mn
    ctr = (mn + mx) / 2
    print('MODEL', os.path.basename(path), 'meshes', len(meshes), 'tris', tris, 'size', tuple(round(x, 3) for x in size), 'arm', len([o for o in bpy.data.objects if o.type == 'ARMATURE']))
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = os.environ.get('CAT_COLOR', 'TEXTURE')
    sh.show_cavity = False
    sh.show_shadows = False
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x = int(os.environ.get('CAT_RX', '420'))
    sc.render.resolution_y = int(os.environ.get('CAT_RY', '520'))
    w = bpy.data.worlds.new('w'); w.use_nodes = False; w.color = (0.55, 0.57, 0.6); sc.world = w
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = max(size) * 1.25
    cam.data.clip_end = 1000
    sheet_files = []
    for i, az in enumerate((0, 90, 180, 270)):
        a = math.radians(az)
        d = max(size) * 3
        cam.location = ctr + Vector((math.sin(a) * d, -math.cos(a) * d, size.z * 0.25))
        direction = ctr - cam.location
        cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        fp = os.path.join(OUT, '_tmp_%d.png' % i)
        sc.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        sheet_files.append(fp)
    name = os.path.splitext(os.path.basename(path))[0][:24]
    # combine with Blender images (no PIL in Blender python)
    imgs = [bpy.data.images.load(f) for f in sheet_files]
    w0, h0 = imgs[0].size
    out = bpy.data.images.new('sheet', w0 * 4, h0)
    buf = []
    px = [list(im.pixels) for im in imgs]
    # interleave rows
    row = w0 * 4
    full = []
    for y in range(h0):
        for k in range(4):
            full.extend(px[k][y * row:(y + 1) * row])
    out.pixels = full
    out.filepath_raw = os.path.join(OUT, name + '_sheet.png')
    out.file_format = 'PNG'
    out.save()
    for f in sheet_files:
        try:
            os.remove(f)
        except OSError:
            pass


for m in MODELS:
    try:
        render_model(m)
    except Exception as e:
        print('FAILED', m, e)
