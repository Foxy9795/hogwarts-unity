"""Normalise a downloaded car model for the game.
  blender -b -P tools/blender/import_car.py -- <file.glb|.fbx|.obj> [--name ford_escort] [--length 4.2] [--flip]
Result: Assets/Resources/Cars/<name>.fbx (nose toward +Z in Unity, wheels on y=0, centred, scaled to --length metres).
Put downloaded models anywhere (e.g. Incoming/cars/), run this once per model, then re-run tools/blender/privet.py:
cars in the driveways are then taken from Assets/Resources/Cars instead of the built-in generic body. Check each model's licence."""
import math, os, sys
import bpy
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if not args:
    raise SystemExit('usage: import_car.py -- model.(glb|fbx|obj) [--name n] [--length 4.2] [--flip]')
src = args[0]
name = args[args.index('--name') + 1] if '--name' in args else os.path.splitext(os.path.basename(src))[0].lower().replace(' ', '_')
length = float(args[args.index('--length') + 1]) if '--length' in args else 4.2
flip = '--flip' in args
rotx = float(args[args.index('--rotx') + 1]) if '--rotx' in args else 0.0
roty = float(args[args.index('--roty') + 1]) if '--roty' in args else 0.0
body_rgb = tuple(float(x) for x in args[args.index('--body') + 1].split(',')) if '--body' in args else (0.03, 0.035, 0.06)
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
out = os.path.join(ROOT, 'Assets', 'Resources', 'Cars', name + '.fbx')

bpy.ops.wm.read_factory_settings(use_empty=True)
ext = os.path.splitext(src)[1].lower()
if ext in ('.glb', '.gltf'):
    bpy.ops.import_scene.gltf(filepath=src)
elif ext == '.fbx':
    bpy.ops.import_scene.fbx(filepath=src)
elif ext == '.obj':
    bpy.ops.wm.obj_import(filepath=src)
else:
    raise SystemExit('unsupported format ' + ext)

meshes = [o for o in bpy.data.objects if o.type == 'MESH']


def repair_unreadable_textures():
    """Some downloads use GPU-compressed textures (.etc/.ktx) Blender cannot decode: they come out white. Replace such
    materials with plain colours (body colour from --body) so the car still looks right."""
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf is None:
            continue
        bc = bsdf.inputs['Base Color']
        tex = next((l.from_node for l in bc.links if l.from_node.type == 'TEX_IMAGE'), None)
        img = tex.image if tex else None
        bad = img is not None and (img.size[0] == 0 or img.size[1] == 0 or '.etc' in img.name.lower() or '.ktx' in img.name.lower())
        if not bad and img is not None:
            continue
        name = (img.name if img else m.name).lower()
        colour = body_rgb
        smooth = 0.25
        if 'light' in name:
            colour, smooth = (0.75, 0.75, 0.70), 0.2
        elif 'badge' in name or 'chrome' in name:
            colour, smooth = (0.60, 0.60, 0.62), 0.2
        elif 'wheel' in name or 'rim' in name:
            colour, smooth = (0.55, 0.55, 0.58), 0.3
        elif 'tyre' in name or 'tire' in name:
            colour, smooth = (0.025, 0.025, 0.025), 0.6
        elif 'rotor' in name or 'disc' in name:
            colour, smooth = (0.30, 0.30, 0.32), 0.4
        elif 'cab' in name or 'interior' in name or 'chassis' in name or 'misc' in name:
            colour, smooth = (0.06, 0.06, 0.06), 0.6
        elif img is None:
            colour, smooth = (0.02, 0.03, 0.04), 0.05          # untextured material: glass
        for l in list(bc.links):
            m.node_tree.links.remove(l)
        bc.default_value = (*colour, 1.0)
        bsdf.inputs['Roughness'].default_value = smooth
        print('repaired', m.name, name)


repair_unreadable_textures()


def clip_parts():
    """--clip NAMEPART:Z deletes faces above height Z (blender z-up, metres, before scaling) in meshes whose name contains NAMEPART.
    Used to cut a racing wing off a boot lid."""
    import bmesh
    for i, v in enumerate(args):
        if v != '--clip':
            continue
        part, z = args[i + 1].split(':')
        z = float(z)
        for o in [o for o in bpy.data.objects if o.type == 'MESH' and part.lower() in o.name.lower()]:
            bm = bmesh.new(); bm.from_mesh(o.data)
            kill = [f for f in bm.faces if (o.matrix_world @ f.calc_center_median()).z > z]
            bmesh.ops.delete(bm, geom=kill, context='FACES')
            bm.to_mesh(o.data); bm.free()
            print('clipped', o.name, len(kill), 'faces')


clip_parts()


def prune_strays():
    """Some downloads contain duplicate/loose parts (e.g. extra wheels floating above and below the body). Delete meshes whose
    centre lies outside the car body's box (Blender: z is up)."""
    def box(o):
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        return lo, hi
    bpy.context.view_layer.update()
    body = max(meshes, key=lambda o: (box(o)[1] - box(o)[0]).x * (box(o)[1] - box(o)[0]).y * (box(o)[1] - box(o)[0]).z)
    blo, bhi = box(body)
    sz = bhi - blo
    removed = 0
    for o in list(meshes):
        if o is body:
            continue
        lo, hi = box(o)
        c = (lo + hi) / 2
        if c.z > bhi.z + 0.02 * sz.z or c.z < blo.z - 0.02 * sz.z or abs(c.x - (blo.x + bhi.x) / 2) > 0.62 * sz.x or abs(c.y - (blo.y + bhi.y) / 2) > 0.62 * sz.y:
            bpy.data.objects.remove(o, do_unlink=True)
            removed += 1
    meshes[:] = [o for o in bpy.data.objects if o.type == 'MESH']
    print('pruned stray parts:', removed, 'kept', len(meshes))


if '--noprune' not in args:
    prune_strays()
# one root so the whole car moves together
root = bpy.data.objects.new('car_root', None)
bpy.context.scene.collection.objects.link(root)
for o in bpy.data.objects:
    if o is not root and o.parent is None:
        o.parent = root
bpy.context.view_layer.update()


def bounds():
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


lo, hi = bounds()
if (hi.x - lo.x) > (hi.y - lo.y):                     # long axis along X: turn it to Y
    root.rotation_euler.z += math.radians(90)
    bpy.context.view_layer.update()
if flip:
    root.rotation_euler.z += math.radians(180)
    bpy.context.view_layer.update()
if rotx or roty:
    root.rotation_euler.x += math.radians(rotx)       # some downloads come in upside down / Z-forward
    root.rotation_euler.y += math.radians(roty)
    bpy.context.view_layer.update()
root.rotation_euler.z += math.radians(180)   # Unity's importer turns the model 180 degrees: nose ends up toward +Z
bpy.context.view_layer.update()
lo, hi = bounds()
s = length / (hi.y - lo.y)
root.scale = (s, s, s)
bpy.context.view_layer.update()
lo, hi = bounds()
root.location += Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
bpy.context.view_layer.update()
import tempfile
_tex = tempfile.mkdtemp(prefix='cartex_')
for _img in bpy.data.images:
    if _img.size[0] > 0 and _img.type == 'IMAGE':
        _fn = os.path.join(_tex, ''.join(ch if ch.isalnum() else '_' for ch in os.path.splitext(_img.name)[0]) + '.png')
        try:
            _img.filepath_raw = _fn
            _img.file_format = 'PNG'
            _img.save()
        except Exception as _e:
            print('could not save image', _img.name, _e)
# bake every transform into the meshes (no rotated parent node in the FBX: Unity and Blender then agree on orientation)
if '--keeproot' not in args:
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    bpy.data.objects.remove(root, do_unlink=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.object.select_all(action='SELECT')
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'MESH', 'EMPTY'}, path_mode='COPY', embed_textures=False,
                         apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True,
                         axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False)
print('exported', out, 'size', [round(v, 2) for v in (hi - lo)])
