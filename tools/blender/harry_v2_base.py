"""HarryV2 step 1: the MPFB (MakeHuman) child body, tuned to a thin 11-year-old boy, baked, rigged with the 'game_engine' skeleton.
   import harry_v2_base as hb;  body, rig = hb.build()
Run inside Blender with the MPFB extension enabled (see docs/ART_PIPELINE.md)."""
import os, sys, math
import bpy
from mathutils import Vector

from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
from bl_ext.user_default.mpfb.services.locationservice import LocationService

TARGET_HEIGHT = 1.42            # Harry is small for his age

MACRO = {'gender': 1.0, 'age': 0.1875, 'muscle': 0.05, 'weight': 0.10, 'proportions': 0.5, 'height': 0.50}

# Fine facial/body targets (MakeHuman names, weight 0..1). *-decr / *-incr pairs are two targets; the sign is in the name.
# Harry: thin oval face, hollow-ish cheeks, small straight nose, big wide eyes, slight ears, narrow chin and neck.
FACE_TARGETS = {
    'l-cheek-volume-decr': 0.18, 'r-cheek-volume-decr': 0.18,
    'chin-width-decr': 0.18, 'chin-prominent-incr': 0.08,
    'head-round': 0.20,
    'nose-scale-vert-decr': 0.12, 'nose-width1-decr': 0.22, 'nose-point-width-decr': 0.2,
    'nose-nostrils-width-decr': 0.15, 'nose-volume-decr': 0.1,
    'l-eye-scale-incr': 0.15, 'r-eye-scale-incr': 0.15,
    'mouth-scale-horiz-incr': 0.1, 'mouth-lowerlip-volume-decr': 0.15,
    'l-ear-wing-incr': 0.30, 'r-ear-wing-incr': 0.30,
    'forehead-temple-decr': 0.2,
}


def build(face_targets=None, macro=None, height=TARGET_HEIGHT, verbose=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = TargetService.get_default_macro_info_dict()
    m.update(macro or MACRO)
    m['race'] = {'asian': 0.0, 'caucasian': 1.0, 'african': 0.0}
    body = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True,
                                     feet_on_ground=True, scale=0.1, macro_detail_dict=m)
    body.name = 'Harry_Body'
    ft = FACE_TARGETS if face_targets is None else face_targets
    for name, w in ft.items():
        if w <= 0:
            continue
        p = TargetService.target_full_path(name.split('/')[-1])
        if not p:
            print('target not found', name)
            continue
        TargetService.load_target(body, p, weight=w)
    TargetService.bake_targets(body)
    # measure the visible body (vertex group 'body') and scale to the wanted height, feet on z = 0
    bi = body.vertex_groups['body'].index
    zs = [v.co.z for v in body.data.vertices if any(g.group == bi for g in v.groups)]
    cur = max(zs) - min(zs)
    s = height / cur
    body.scale = (s, s, s)
    bpy.context.view_layer.objects.active = body
    body.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    zs = [v.co.z for v in body.data.vertices if any(g.group == bi for g in v.groups)]
    body.location.z -= min(zs)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if verbose:
        print('HARRY base height before scale %.3f scale %.3f' % (cur, s))
    rig = HumanService.add_builtin_rig(body, 'game_engine', import_weights=True)
    rig.name = 'Armature'
    return body, rig


def evaluated_body_copy(body, name='Harry_BodyMasked'):
    """Apply the 'hide helpers' mask (drops the helper geometry: eyes, teeth, skirt, genitals...) into a fresh mesh object that keeps
    the vertex groups; the armature modifier is NOT applied. The original basemesh is hidden."""
    saved = {}
    for md in body.modifiers:
        saved[md.name] = md.show_viewport
        if md.type == 'ARMATURE':
            md.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    me.name = name
    for md in body.modifiers:
        md.show_viewport = saved[md.name]
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = body.matrix_world
    for g in body.vertex_groups:                       # new_from_object keeps per-vertex weights but not the group list
        if g.name not in ob.vertex_groups:
            ob.vertex_groups.new(name=g.name)
    return ob


def bone_world(rig, name, tail=False):
    pb = rig.pose.bones[name]
    return rig.matrix_world @ (Vector(pb.tail) if tail else Vector(pb.head))
