"""Smooth tabby cat sitting upright (McGonagall's form): a skeleton of edges with per-vertex radii -> Skin modifier -> Subdivision -> UVs.
  blender -b -P tools/blender/make_cat.py [-- --preview]
Output: Assets/Resources/Props/cat_tabby.fbx (nose toward +Z in Unity, base on y=0, ~0.42 m tall sitting) + spectacle-ring eye details.
Textures: cat_fur (assets/Art/Textures/cat_fur) is applied in Unity via the 'cat_fur' material."""
import os, sys, math, tempfile
import bpy, bmesh
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'Assets', 'Resources', 'Props', 'cat_tabby.fbx')

bpy.ops.wm.read_factory_settings(use_empty=True)

# (name) -> (x, y, z, radius_x, radius_y); y is forward (cat faces +y in Blender here), z up. Units: metres.
N = {
    'tail_tip': (0.20, -0.20, 0.05, 0.010, 0.010),
    'tail_c':   (0.19, -0.24, 0.02, 0.020, 0.020),
    'tail_b':   (0.10, -0.26, 0.015, 0.032, 0.030),
    'hip':      (0.00, -0.10, 0.100, 0.100, 0.105),
    'belly':    (0.00, -0.02, 0.085, 0.085, 0.085),
    'chest':    (0.00, 0.040, 0.150, 0.085, 0.072),
    'neck':     (0.00, 0.062, 0.215, 0.044, 0.040),
    'head':     (0.00, 0.080, 0.275, 0.082, 0.070),
    'head_top': (0.00, 0.074, 0.300, 0.062, 0.055),
    'muzzle':   (0.00, 0.138, 0.262, 0.036, 0.034),
    'nose':     (0.00, 0.166, 0.264, 0.011, 0.011),
    'ear_l':    (-0.045, 0.070, 0.326, 0.020, 0.010),
    'ear_r':    (0.045, 0.070, 0.326, 0.020, 0.010),
    'ear_l_t':  (-0.052, 0.066, 0.372, 0.007, 0.004),
    'ear_r_t':  (0.052, 0.066, 0.372, 0.007, 0.004),
    'fl_top':   (-0.045, 0.058, 0.150, 0.034, 0.030),
    'fr_top':   (0.045, 0.058, 0.150, 0.034, 0.030),
    'fl_mid':   (-0.045, 0.092, 0.080, 0.022, 0.022),
    'fr_mid':   (0.045, 0.092, 0.080, 0.022, 0.022),
    'fl_paw':   (-0.045, 0.112, 0.020, 0.026, 0.034),
    'fr_paw':   (0.045, 0.112, 0.020, 0.026, 0.034),
    'bl_thigh': (-0.088, -0.110, 0.080, 0.052, 0.062),
    'br_thigh': (0.088, -0.110, 0.080, 0.052, 0.062),
    'bl_paw':   (-0.072, -0.010, 0.018, 0.025, 0.045),
    'br_paw':   (0.072, -0.010, 0.018, 0.025, 0.045),
}
E = [('tail_tip', 'tail_c'), ('tail_c', 'tail_b'), ('tail_b', 'hip'), ('hip', 'belly'), ('belly', 'chest'), ('chest', 'neck'), ('neck', 'head'), ('head', 'head_top'),
     ('head', 'muzzle'), ('muzzle', 'nose'), ('head', 'ear_l'), ('ear_l', 'ear_l_t'), ('head', 'ear_r'), ('ear_r', 'ear_r_t'),
     ('chest', 'fl_top'), ('fl_top', 'fl_mid'), ('fl_mid', 'fl_paw'), ('chest', 'fr_top'), ('fr_top', 'fr_mid'), ('fr_mid', 'fr_paw'),
     ('hip', 'bl_thigh'), ('bl_thigh', 'bl_paw'), ('hip', 'br_thigh'), ('br_thigh', 'br_paw')]

# ---- body from metaballs: overlapping ellipsoids fuse into smooth, fur-like volumes
mb = bpy.data.metaballs.new('catmb')
mb.resolution = 0.004
mb.render_resolution = 0.004
mb.threshold = 0.5
ob = bpy.data.objects.new('Cat', mb)
bpy.context.scene.collection.objects.link(ob)
bpy.context.view_layer.objects.active = ob


def ball(x, y, z, rx, ry, rz, stiff=2.0, rot=None):
    e = mb.elements.new(type='ELLIPSOID')
    e.co = (x, y, z)
    e.radius = 1.0
    e.size_x, e.size_y, e.size_z = rx, ry, rz
    e.stiffness = stiff
    if rot is not None:
        e.rotation = rot
    return e


# sitting tabby, nose toward +y, body upright like a cat on a wall. Sizes are half-extents in metres.
ball(0.00, -0.060, 0.085, 0.105, 0.115, 0.085, 2.5)     # haunches
ball(0.00, -0.035, 0.150, 0.090, 0.095, 0.100, 2.5)     # belly
ball(0.00,  0.020, 0.215, 0.080, 0.070, 0.100, 2.5)     # chest
ball(0.00,  0.050, 0.275, 0.050, 0.050, 0.055, 2.5)     # neck
ball(0.00,  0.072, 0.335, 0.080, 0.068, 0.065, 2.5)     # head
ball(0.00,  0.122, 0.315, 0.040, 0.040, 0.032, 2.5)     # muzzle
ball(-0.048, 0.064, 0.388, 0.034, 0.015, 0.040, 2.5)    # left ear
ball(0.048,  0.064, 0.388, 0.034, 0.015, 0.040, 2.5)    # right ear
ball(-0.052, 0.064, 0.418, 0.016, 0.010, 0.020, 2.5)    # ear tips
ball(0.052,  0.064, 0.418, 0.016, 0.010, 0.020, 2.5)
ball(-0.050, 0.060, 0.065, 0.034, 0.048, 0.070, 2.5)    # front legs, down to the paws
ball(0.050,  0.060, 0.065, 0.034, 0.048, 0.070, 2.5)
ball(-0.050, 0.050, 0.150, 0.036, 0.050, 0.095, 2.5)
ball(0.050,  0.050, 0.150, 0.036, 0.050, 0.095, 2.5)
ball(-0.090, 0.000, 0.040, 0.046, 0.085, 0.042, 2.5)    # hind feet resting forward
ball(0.090,  0.000, 0.040, 0.046, 0.085, 0.042, 2.5)
for (tx, ty, tz, sx, sy, sz) in ((0.075, -0.140, 0.050, 0.052, 0.062, 0.042), (0.105, -0.165, 0.045, 0.050, 0.052, 0.040), (0.140, -0.172, 0.040, 0.050, 0.046, 0.038),
                                 (0.170, -0.152, 0.040, 0.046, 0.050, 0.037), (0.188, -0.118, 0.040, 0.044, 0.052, 0.036), (0.192, -0.075, 0.042, 0.040, 0.050, 0.034),
                                 (0.178, -0.035, 0.042, 0.036, 0.042, 0.032)):
    ball(tx, ty, tz, sx, sy, sz, 3.0)                        # tail wrapped round the front of the paws
bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True)
bpy.ops.object.convert(target='MESH')
ob = bpy.context.view_layer.objects.active
ob.name = 'Cat'
bm_l = bmesh.new(); bm_l.from_mesh(ob.data); bm_l.faces.ensure_lookup_table()
seen = set(); islands = []
for f in bm_l.faces:
    if f.index in seen: continue
    st = [f]; seen.add(f.index); isl = [f]
    while st:
        c = st.pop()
        for e in c.edges:
            for n in e.link_faces:
                if n.index not in seen: seen.add(n.index); st.append(n); isl.append(n)
    islands.append(isl)
big = max(len(i) for i in islands)
kill = [f for i in islands if len(i) < 0.2 * big for f in i]
bmesh.ops.delete(bm_l, geom=kill, context='FACES')
bm_l.to_mesh(ob.data); bm_l.free()
print('islands', len(islands), 'removed', len(kill))
# Decimate lightly for game use.
dec = ob.modifiers.new('dec', 'DECIMATE')
dec.ratio = 0.35
dg = bpy.context.evaluated_depsgraph_get()
ev = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
ob.modifiers.clear()
ob.data = ev
for p in ob.data.polygons:
    p.use_smooth = True
print('cat tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))
N = {'head': (0.0, 0.072, 0.335)}

# stripes / spectacle rings via vertex colours are skipped: the fur texture carries the tabby pattern. UVs: box projection in object space.
bm = bmesh.new()
bm.from_mesh(ob.data)
uvl = bm.loops.layers.uv.verify()
for f in bm.faces:
    n = f.normal
    ax = max(range(3), key=lambda i: abs(n[i]))
    for l in f.loops:
        c = l.vert.co
        u, v = [(c.y, c.z), (c.x, c.z), (c.x, c.y)][ax]
        l[uvl].uv = (u * 3.0, v * 3.0)
bm.to_mesh(ob.data)
bm.free()
mat = bpy.data.materials.new('cat_fur')
ob.data.materials.append(mat)


def add_eye_parts():
    # eyes (amber almonds with slit pupils) and dark spectacle rings sit as separate small meshes parented to the cat
    head = Vector(N['head'][:3])
    eye_mat = bpy.data.materials.new('cat_eye')
    ring_mat = bpy.data.materials.new('cat_dark')
    for sx, nm in ((-1, 'l'), (1, 'r')):
        c = head + Vector((sx * 0.036, 0.052, 0.004))
        bm2 = bmesh.new()
        r = bmesh.ops.create_uvsphere(bm2, u_segments=20, v_segments=12, radius=0.0115)
        bmesh.ops.scale(bm2, vec=(1.0, 0.45, 0.8), verts=r['verts'])
        bmesh.ops.translate(bm2, vec=c, verts=r['verts'])
        em = bpy.data.meshes.new('eye_' + nm)
        bm2.to_mesh(em)
        bm2.free()
        for p in em.polygons:
            p.use_smooth = True
        eo = bpy.data.objects.new('Cat_eye_' + nm, em)
        bpy.context.scene.collection.objects.link(eo)
        em.materials.append(eye_mat)
        eo.parent = ob
        # spectacle ring: a torus-like flat ring around the eye
        bm3 = bmesh.new()
        segs = 28
        R0, R1 = 0.0165, 0.0125
        ring = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            ring.append((bm3.verts.new((c.x + R1 * math.cos(a) * 1.15, c.y - 0.0005, c.z + R1 * math.sin(a) * 0.95)),
                         bm3.verts.new((c.x + R0 * math.cos(a) * 1.15, c.y - 0.0005, c.z + R0 * math.sin(a) * 0.95))))
        for i in range(segs):
            a0, a1 = ring[i], ring[(i + 1) % segs]
            bm3.faces.new((a0[0], a0[1], a1[1], a1[0]))
        rm = bpy.data.meshes.new('ring_' + nm)
        bm3.to_mesh(rm)
        bm3.free()
        ro = bpy.data.objects.new('Cat_ring_' + nm, rm)
        bpy.context.scene.collection.objects.link(ro)
        rm.materials.append(ring_mat)
        ro.parent = ob


add_eye_parts()
bpy.context.view_layer.update()
# base on z=0, normalise
pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
lo = min(p.z for p in pts)
ob.location.z -= lo
for ch in ob.children:
    pass
bpy.context.view_layer.update()
# Unity's importer turns the model 180 degrees about the vertical axis: face the cat toward -Y in Blender so it faces +Z... (pre-rotate)
ob.rotation_euler.z += math.pi
ob.scale = (1.25, 1.25, 1.25)                          # sitting height about 40 cm
bpy.context.view_layer.update()

tex = tempfile.mkdtemp(prefix='cattex_')
bpy.ops.object.select_all(action='SELECT')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={'MESH'}, path_mode='COPY', embed_textures=False, apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, axis_forward='-Z', axis_up='Y',
                         mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False)
print('exported', OUT, 'height', round(max((ob.matrix_world @ Vector(c)).z for c in ob.bound_box), 3))
if '--preview' in sys.argv:
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'MATERIAL'
    for m in bpy.data.materials:
        m.diffuse_color = {'cat_fur': (0.55, 0.52, 0.47, 1), 'cat_eye': (0.9, 0.8, 0.1, 1), 'cat_dark': (0.1, 0.08, 0.06, 1)}.get(m.name, (0.5, 0.5, 0.5, 1))
    sc.render.resolution_x, sc.render.resolution_y = 600, 700
    sc.world = bpy.data.worlds.new('w')
    sc.world.color = (0.6, 0.65, 0.7)
    for i, (az, el) in enumerate(((0, 8), (50, 12), (180, 8))):
        cam = bpy.data.objects.new('c%d' % i, bpy.data.cameras.new('c%d' % i))
        sc.collection.objects.link(cam)
        c = Vector((0, 0, 0.22))
        d = 1.2
        cam.location = c + Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el)))) * d
        cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = 70
        sc.camera = cam
        sc.render.filepath = os.path.join(ROOT, 'docs', 'previews', 'cat_%d.png' % i)
        bpy.ops.render.render(write_still=True)
