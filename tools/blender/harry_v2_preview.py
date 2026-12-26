"""Preview helpers for the HarryV2 build: HDRI sky lighting like the game's overcast November sky, face close-up and full-body cameras,
Cycles (CPU, denoised) or Workbench renders.   import harry_v2_preview as pv"""
import os, math
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
HDR = os.path.join(ROOT, 'Incoming', 'sky', 'kloofendal_overcast_puresky_1k.hdr')


def setup_world(strength=1.0, rot_deg=0.0, hdr=HDR, sun=0.0, sun_dir=(0.35, -0.55, 0.75)):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('pvw')
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    if os.path.exists(hdr):
        env.image = bpy.data.images.load(hdr)
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value[2] = math.radians(rot_deg)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = strength
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    sc.world = w
    if sun > 0:
        ld = bpy.data.lights.new('pvsun', 'SUN')
        ld.energy = sun
        ld.angle = math.radians(8)
        ld.color = (1.0, 0.96, 0.9)
        lo = bpy.data.objects.new('pvsun', ld)
        sc.collection.objects.link(lo)
        d = Vector(sun_dir)
        lo.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()


def camera(name, pos, target, lens=85.0):
    sc = bpy.context.scene
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    sc.collection.objects.link(cam)
    cam.location = pos
    cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    cam.data.clip_end = 100
    cam.data.sensor_width = 36
    sc.camera = cam
    return cam


def render(path, w=800, h=800, engine='CYCLES', samples=48):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.filepath = path
    sc.render.image_settings.file_format = 'PNG'
    if engine == 'CYCLES':
        sc.render.engine = 'CYCLES'
        sc.cycles.device = 'CPU'
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
        try:
            sc.cycles.denoiser = 'OPENIMAGEDENOISE'
        except Exception:
            pass
        sc.cycles.max_bounces = 6
        sc.cycles.transparent_max_bounces = 16
        sc.view_settings.view_transform = 'Standard'
        try:
            sc.view_settings.look = 'None'
        except Exception:
            pass
    else:
        sc.render.engine = 'BLENDER_WORKBENCH'
        sc.display.shading.light = 'STUDIO'
        sc.display.shading.color_type = 'TEXTURE'
    bpy.ops.render.render(write_still=True)
    return path


def head_pos(rig=None, default=(0.0, 0.0, 1.30)):
    if rig is not None and 'head' in rig.pose.bones:
        pb = rig.pose.bones['head']
        return rig.matrix_world @ ((Vector(pb.head) + Vector(pb.tail)) / 2.0)
    return Vector(default)


def shots(prefix, face_target, body_h=1.42, samples=48, engine='CYCLES', views=('face', 'face3q', 'faceside', 'body_front', 'body_back', 'body_3q')):
    """face_target = world position of the middle of the face. Camera distances: face 1.5 m; body 4 m."""
    ft = Vector(face_target)
    for v in views:
        if v == 'face':
            camera('c_face', ft + Vector((0, -1.5, 0)), ft, 130)
            render(prefix + '_face.png', 800, 800, engine, samples)
        elif v == 'face3q':
            d = Vector((0.62, -0.78, 0.04)).normalized() * 1.5
            camera('c_face3q', ft + d, ft, 130)
            render(prefix + '_face3q.png', 800, 800, engine, samples)
        elif v == 'faceside':
            camera('c_faceside', ft + Vector((1.5, 0, 0)), ft, 130)
            render(prefix + '_faceside.png', 800, 800, engine, samples)
        elif v == 'face_close':
            camera('c_faceclose', ft + Vector((0, -0.9, 0)), ft, 135)
            render(prefix + '_faceclose.png', 900, 900, engine, samples)
        elif v.startswith('body'):
            t = Vector((0, 0, body_h * 0.52))
            if v == 'body_front':
                d = Vector((0, -1, 0.05))
            elif v == 'body_back':
                d = Vector((0, 1, 0.05))
            else:
                d = Vector((0.62, -0.78, 0.05))
            camera('c_' + v, t + d.normalized() * 4.0, t, 50)
            render(prefix + '_' + v + '.png', 600, 900, engine, samples)
