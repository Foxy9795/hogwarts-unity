"""Generate Harry (age 11) with MPFB (MakeHuman for Blender, CC0 output) and export Assets/Characters/Harry.fbx.
Run: blender -b -P tools/blender/harry.py        Needs the MPFB extension + CC0 asset packs (see docs/ART_PIPELINE.md)."""
import os, sys, traceback
import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'Assets', 'Resources', 'Characters', 'Harry.fbx')
TARGET_HEIGHT = 1.40          # Harry is small for his age

from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
from bl_ext.user_default.mpfb.services.locationservice import LocationService

DATA = LocationService.get_user_data()


def asset(*parts):
    p = os.path.join(DATA, *parts)
    if not os.path.exists(p):
        raise FileNotFoundError(p)
    return p


def add_glasses_tape(rig):
    """A little Sellotape on the bridge of the glasses (Harry's mended glasses), skinned 100% to the head bone."""
    import bmesh
    from mathutils import Vector
    gl = next((o for o in bpy.data.objects if o.type == 'MESH' and 'glasses' in o.name.lower()), None)
    if gl is None:
        print('no glasses found for tape')
        return
    dg = bpy.context.evaluated_depsgraph_get()
    ev = gl.evaluated_get(dg)
    me = ev.to_mesh()
    pts = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    mid = [p for p in pts if abs(p.x) < 0.012]
    zs = [p.z for p in pts]
    zc = sum(p.z for p in mid) / len(mid) if mid else (max(zs) + min(zs)) / 2
    yf = min(p.y for p in mid) if mid else min(p.y for p in pts)
    import math as _m
    bm = bmesh.new()
    for ang, sc in ((0.0, (0.016, 0.004, 0.0055)),):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=sc, verts=r['verts'])
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=__import__('mathutils').Matrix.Rotation(_m.radians(ang), 3, 'Y'), verts=r['verts'])
        bmesh.ops.translate(bm, vec=(0.0, yf - 0.0035, zc + 0.002), verts=r['verts'])
    m = bpy.data.meshes.new('GlassesTape')
    bm.to_mesh(m)
    bm.free()
    ob = bpy.data.objects.new('Harry_GlassesTape', m)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new('tape_cream')
    m.materials.append(mat)
    vg = ob.vertex_groups.new(name='head')
    vg.add([v.index for v in m.vertices], 1.0, 'REPLACE')
    ob.parent = rig
    mod = ob.modifiers.new('Armature', 'ARMATURE')
    mod.object = rig
    print('tape at', round(yf, 3), round(zc, 3))


def replace_eyes(rig):
    """The MakeHuman eye texture maps unreliably after export, so build the eyes from geometry: white sclera, green iris, black pupil.
    One object ('Harry_Eyes', 3 material slots) skinned 100% to the head bone."""
    import bmesh, math
    from mathutils import Vector
    old = next((ob for ob in bpy.data.objects if ob.type == 'MESH' and 'high-poly' in ob.name), None)
    if old is None:
        print('no eye mesh found')
        return
    dg = bpy.context.evaluated_depsgraph_get()
    ev = old.evaluated_get(dg)
    me = ev.to_mesh()
    pts = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    centres = []
    for sign in (-1, 1):
        side = [p for p in pts if (p.x * sign) > 0]
        c = sum(side, Vector()) / len(side)
        r = (max(p.x for p in side) - min(p.x for p in side)) / 2.0
        centres.append((c, r))
    bpy.data.objects.remove(old, do_unlink=True)
    bm = bmesh.new()
    for c, r in centres:
        res = bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=r * 0.62)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=__import__('mathutils').Matrix.Rotation(math.radians(90), 3, 'X'), verts=res['verts'])   # pole -> gaze axis: a perfectly round iris and pupil
        for v in res['verts']:
            v.co += c + Vector((0, 0.007, 0))
        # sphere poles point along +z; the eye looks toward -y: classify faces by angle from the gaze direction
        gaze = Vector((0, -1, 0))
        for f in bm.faces:
            if f.verts[0] in res['verts']:
                n = (f.calc_center_median() - c - Vector((0, 0.007, 0))).normalized()
                ang = math.degrees(math.acos(max(-1.0, min(1.0, n.dot(gaze)))))
                f.material_index = 2 if ang < 14 else 1 if ang < 40 else 0
                f.smooth = True
        # stretch only the white outwards so it fills the almond-shaped eye socket, keeping the iris round
        ctr = c + Vector((0, 0.007, 0))
        for v in res['verts']:
            rel = v.co - ctr
            if rel.length < 1e-6:
                continue
            ang = math.degrees(math.acos(max(-1.0, min(1.0, rel.normalized().dot(gaze)))))
            t = max(0.0, min(1.0, (ang - 30.0) / 30.0))
            t = t * t * (3 - 2 * t)
            v.co = ctr + Vector((rel.x * (1.0 + 0.62 * t), rel.y, rel.z * (1.0 + 0.22 * t)))
    m = bpy.data.meshes.new('HarryEyes')
    bm.to_mesh(m)
    bm.free()
    for name, col, rough in (('eye_sclera', (0.92, 0.90, 0.88, 1), 0.25), ('eye_iris', (0.10, 0.34, 0.12, 1), 0.2), ('eye_pupil', (0.01, 0.01, 0.01, 1), 0.1)):
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = col
        m.materials.append(mat)
    ob = bpy.data.objects.new('Harry_Eyes', m)
    bpy.context.scene.collection.objects.link(ob)
    vg = ob.vertex_groups.new(name='head')
    vg.add([v.index for v in m.vertices], 1.0, 'REPLACE')
    ob.parent = rig
    mod = ob.modifiers.new('Armature', 'ARMATURE')
    mod.object = rig
    print('eyes rebuilt', [(tuple(round(x, 3) for x in c), round(r, 4)) for c, r in centres])


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    macro = TargetService.get_default_macro_info_dict()
    macro.update({'gender': 0.85, 'age': 0.1875, 'muscle': 0.08, 'weight': 0.10, 'proportions': 0.5, 'height': 0.30})
    macro['race'] = {'asian': 0.0, 'caucasian': 1.0, 'african': 0.0}
    body = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True,
                                     feet_on_ground=True, scale=0.1, macro_detail_dict=macro)
    body.name = 'Harry_Body'
    # Age/height live in shape keys; bake them so the rig and clothes fit the child's real proportions, then stand on z=0.
    TargetService.bake_targets(body)
    low = min(v.co.z for v in body.data.vertices)
    body.location.z -= low
    bpy.context.view_layer.objects.active = body
    body.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    rig = HumanService.add_builtin_rig(body, 'game_engine', import_weights=True)
    print('rig', rig.name if rig else None)

    HumanService.set_character_skin(asset('skins', 'young_caucasian_female', 'young_caucasian_female.mhmat'), body, skin_type='MAKESKIN')

    for kind, rel in (('Eyes', ('eyes', 'high-poly', 'high-poly.mhclo')),
                      ('Eyebrows', ('eyebrows', 'eyebrow001', 'eyebrow001.mhclo')),
                      ('Eyelashes', ('eyelashes', 'eyelashes01', 'eyelashes01.mhclo')),
                      ('Hair', ('hair', os.environ.get('HARRY_HAIR', 'short02'), os.environ.get('HARRY_HAIR', 'short02') + '.mhclo')),
                      ('Clothes', ('clothes', 'toigo_fisherman_sweater', 'toigo_fisherman_sweater.mhclo')),
                      ('Clothes', ('clothes', os.environ.get('HARRY_PANTS', 'toigo_wool_pants'), os.environ.get('HARRY_PANTS', 'toigo_wool_pants') + '.mhclo')),
                      ('Clothes', ('clothes', 'shoes02', 'shoes02.mhclo')),
                      ('Clothes', ('clothes', 'toigo_round_glasses_leopard', 'toigo_round_glasses_leopard.mhclo'))):
        try:
            obj = HumanService.add_mhclo_asset(asset(*rel), body, asset_type=kind, subdiv_levels=0, material_type='MAKESKIN')
            print('added', kind, rel[1], obj.name if obj else None)
        except Exception:
            print('FAILED asset', rel)
            traceback.print_exc()

    for o in bpy.data.objects:
        if o.type == 'MESH' and ('short' in o.name or 'hair' in o.name):
            for v in o.data.vertices:
                v.co.z += 0.008
                v.co.y += 0.007
            o.data.update()
    replace_eyes(rig)
    add_glasses_tape(rig)
    # hand-me-down clothes: push the shirt and trousers out along SMOOTH normals (averaged over coincident vertices so seams stay closed)
    from mathutils import Vector as _V
    for o in list(bpy.data.objects):
        amt = 0.020 if 'sweater' in o.name else 0.014 if ('pants' in o.name or 'cargo' in o.name or 'harem' in o.name) else 0.0
        if o.type == 'MESH' and amt:
            me = o.data
            acc = {}
            for v in me.vertices:
                k = (round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4))
                acc[k] = acc.get(k, _V()) + v.normal
            for v in me.vertices:
                k = (round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4))
                n = acc[k]
                if n.length > 1e-6:
                    v.co += n.normalized() * amt
            me.update()
    dg = bpy.context.evaluated_depsgraph_get()
    zs = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name == 'Harry_Body':
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            zs = [(ev.matrix_world @ v.co).z for v in me.vertices]
            ev.to_mesh_clear()
    print('HEIGHT', round(max(zs) - min(zs), 3) if zs else None)
    return body, rig


def preview(outdir):
    from mathutils import Vector
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.render.resolution_x, sc.render.resolution_y = 900, 1100
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.6, 0.65, 0.7)
    for i, (p, l, lens) in enumerate((((0, -4.2, 0.9), (0, 0, 0.72), 40), ((0.9, -1.1, 1.3), (0, 0, 1.2), 70))):
        cam = bpy.data.objects.new('c%d' % i, bpy.data.cameras.new('c%d' % i))
        sc.collection.objects.link(cam)
        cam.location = p
        cam.rotation_euler = (Vector(l) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        sc.camera = cam
        sc.render.filepath = os.path.join(outdir, 'harry%d.png' % i)
        bpy.ops.render.render(write_still=True)


def face_shot(path):
    from mathutils import Vector
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.render.resolution_x, sc.render.resolution_y = 500, 600
    sc.world = bpy.data.worlds.new('wf')
    sc.world.color = (0.6, 0.65, 0.7)
    cam = bpy.data.objects.new('cf', bpy.data.cameras.new('cf'))
    sc.collection.objects.link(cam)
    cam.location = (0.0, -1.1, 1.06)
    cam.rotation_euler = (Vector((0, 0, 1.06)) - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 85
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def body_shot(path):
    from mathutils import Vector
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.render.resolution_x, sc.render.resolution_y = 500, 800
    sc.world = bpy.data.worlds.new('wb')
    sc.world.color = (0.6, 0.65, 0.7)
    cam = bpy.data.objects.new('cb', bpy.data.cameras.new('cb'))
    sc.collection.objects.link(cam)
    cam.location = (0.0, -3.4, 0.62)
    cam.rotation_euler = (Vector((0, 0, 0.62)) - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 50
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def export(rig):
    bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.data.objects:
        if o.type in ('MESH', 'ARMATURE'):
            o.select_set(True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={'ARMATURE', 'MESH'},
                             path_mode='COPY', embed_textures=False, add_leaf_bones=False, bake_anim=True,
                             bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True,
                             bake_anim_step=1.0, bake_anim_simplify_factor=0.0,
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
                             bake_space_transform=True, axis_forward='-Z', axis_up='Y',
                             use_mesh_modifiers=True, mesh_smooth_type='FACE')
    print('exported', OUT)


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harry_anim
body, rig = build()
P = harry_anim.make_actions(rig)
if '--debug' in sys.argv:
    import bpy as _b
    for nm, fr in (('walk', 1), ('walk', 5), ('idle', 1)):
        rig.animation_data.action = _b.data.actions[nm]
        _b.context.scene.frame_set(fr)
        _b.context.view_layer.update()
        harry_anim.report(P, f'{nm} frame {fr}')
        harry_anim.skin_check(P, f'{nm} frame {fr}')
if '--preview' in sys.argv:
    harry_anim.render_poses(P, os.path.join(ROOT, 'docs', 'previews'))
if '--body' in sys.argv:
    body_shot(sys.argv[sys.argv.index('--body') + 1])
    sys.exit(0)
if '--face' in sys.argv:
    face_shot(sys.argv[sys.argv.index('--face') + 1])
    sys.exit(0)
export(rig)
