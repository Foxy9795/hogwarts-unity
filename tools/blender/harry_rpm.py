"""Harry from the downloaded rigged avatar (Ready Player Me style, Mixamo skeleton).
  blender -b -P tools/blender/harry_rpm.py [-- --preview]
Cleans the model, makes the clothes baggy, adds the lightning scar and a taped glasses bridge, authors idle/walk/run/air clips on its
skeleton (tools/blender/harry_anim.py, bones mapped by name) and exports Assets/Resources/Characters/Harry.fbx (textures as files)."""
import os, sys, math, tempfile
import bpy, bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SRC = os.path.join(ROOT, 'Incoming', 'chars_raw', 'harry-potter-rigged-character', 'source', 'harry potter (rigged) character.glb')
OUT = os.path.join(ROOT, 'Assets', 'Resources', 'Characters', 'Harry.fbx')

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
bpy.context.view_layer.update()
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
for o in list(bpy.data.objects):                                   # stray helper sphere in the download
    if o.type == 'MESH' and o.parent is None:
        bpy.data.objects.remove(o, do_unlink=True)
meshes = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
HEIGHT = max((o.matrix_world @ Vector(c)).z for o in meshes.values() for c in o.bound_box)
print('HEIGHT', round(HEIGHT, 3), 'meshes', list(meshes))


def smooth_inflate(o, amount):
    """Push a garment out along vertex normals averaged over coincident vertices (keeps seams closed): hand-me-down fit."""
    me = o.data
    acc = {}
    for v in me.vertices:
        k = (round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4))
        acc[k] = acc.get(k, Vector()) + v.normal
    for v in me.vertices:
        k = (round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4))
        n = acc[k]
        if n.length > 1e-6:
            v.co += n.normalized() * amount
    me.update()


smooth_inflate(meshes['Wolf3D_Outfit_Top'], 0.012 * HEIGHT / 1.88)
smooth_inflate(meshes['Wolf3D_Outfit_Bottom'], 0.010 * HEIGHT / 1.88)


def skin_to_head(ob, group='Head'):
    vg = ob.vertex_groups.new(name=group)
    vg.add([v.index for v in ob.data.vertices], 1.0, 'REPLACE')
    ob.parent = rig
    mod = ob.modifiers.new('Armature', 'ARMATURE')
    mod.object = rig


def world_pts(o):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    pts = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return pts


# ---- taped glasses: a strip of Sellotape across the bridge
gl = world_pts(meshes['Wolf3D_Glasses'])
mid = [p for p in gl if abs(p.x) < 0.012 * HEIGHT / 1.88]
zc = sum(p.z for p in mid) / len(mid) if mid else sum(p.z for p in gl) / len(gl)
yf = min(p.y for p in mid) if mid else min(p.y for p in gl)
S = HEIGHT / 1.88
bm = bmesh.new()
r = bmesh.ops.create_cube(bm, size=1.0)
bmesh.ops.scale(bm, vec=(0.010 * S, 0.003 * S, 0.006 * S), verts=r['verts'])
bmesh.ops.translate(bm, vec=(0.0, yf - 0.0025 * S, zc + 0.001 * S), verts=r['verts'])
tm = bpy.data.meshes.new('GlassesTape')
bm.to_mesh(tm)
bm.free()
tape = bpy.data.objects.new('Harry_GlassesTape', tm)
bpy.context.scene.collection.objects.link(tape)
tm.materials.append(bpy.data.materials.new('tape_cream'))
skin_to_head(tape)
print('tape at y', round(yf, 4), 'z', round(zc, 4))

# ---- lift the front of the fringe so the forehead (and the scar) shows
hair = meshes['Wolf3D_Hair']
hp0 = hair.data
for v in hp0.vertices:
    w = hair.matrix_world @ v.co
    if w.y < yf + 0.02 * S and abs(w.x) < 0.075 * S and w.z > zc + 0.012 * S and w.z < zc + 0.075 * S:
        v.co.z += 0.016 * S
        v.co.y += 0.006 * S
hp0.update()

# ---- lightning scar: a thin zig-zag ribbon lying on the forehead, right side of his face (viewer's left)
hp = world_pts(meshes['Wolf3D_Head'])


def surface_y(x, z, r=0.006 * S):
    ys = [p.y for p in hp if (p.x - x) ** 2 + (p.z - z) ** 2 < r * r]
    return min(ys) if ys else None


sc_x = -0.020 * S                   # Harry's right forehead = viewer's left
sc_z0 = zc + 0.027 * S              # just above the glasses frame
bm = bmesh.new()
zig = [(0.000, 0.000), (-0.006, -0.011), (0.004, -0.014), (-0.004, -0.027)]   # (dx, dz) in metres at Harry scale
prev = None
verts = []
w = 0.0022 * S
for dx, dz in zig:
    x, z = sc_x + dx * S, sc_z0 + dz * S
    y = surface_y(x, z)
    if y is None:
        y = min(p.y for p in hp)
    y -= 0.0012 * S
    verts.append((x, y, z))
quads = []
for a, b in zip(verts[:-1], verts[1:]):
    v0 = bm.verts.new((a[0] - w, a[1], a[2])); v1 = bm.verts.new((a[0] + w, a[1], a[2]))
    v2 = bm.verts.new((b[0] + w, b[1], b[2])); v3 = bm.verts.new((b[0] - w, b[1], b[2]))
    bm.faces.new((v3, v2, v1, v0))     # faces the camera (-y); the material is double-sided in Unity
sm = bpy.data.meshes.new('Scar')
bm.to_mesh(sm)
bm.free()
scar = bpy.data.objects.new('Harry_Scar', sm)
bpy.context.scene.collection.objects.link(scar)
sm.materials.append(bpy.data.materials.new('scar_red'))
skin_to_head(scar)
print('scar at', [tuple(round(c, 3) for c in v) for v in verts])

# ---- animation (idle / walk / run / air) on this skeleton
import harry_anim
P = harry_anim.make_actions(rig)
bpy.context.view_layer.update()

# ---- export (textures as real files next to the FBX)
tex_dir = tempfile.mkdtemp(prefix='harrytex_')
for img in bpy.data.images:
    if img.size[0] > 0 and img.type == 'IMAGE':
        fn = os.path.join(tex_dir, ''.join(ch if ch.isalnum() else '_' for ch in os.path.splitext(img.name)[0]) + '.png')
        try:
            img.filepath_raw = fn
            img.file_format = 'PNG'
            img.save()
        except Exception as e:
            print('could not save', img.name, e)
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o.type in ('MESH', 'ARMATURE'):
        o.select_set(True)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={'ARMATURE', 'MESH'}, path_mode='COPY', embed_textures=False,
                         add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
                         bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0,
                         apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True,
                         axis_forward='-Z', axis_up='Y', use_mesh_modifiers=True, mesh_smooth_type='FACE')
print('exported', OUT)
if '--preview' in sys.argv:
    harry_anim.render_poses(P, os.path.join(ROOT, 'docs', 'previews'))
