"""Quick untextured preview of the exported FBX: blender -b -P tools/blender/preview.py -- out_dir x,y,z lx,ly,lz [more cams...]"""
import bpy, sys, math, os
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]; cams = args[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
bpy.ops.import_scene.fbx(filepath=os.path.join(root, 'Assets/Resources/Places/PrivetDrive.fbx'))
cols = {'red_brick': (.45, .2, .15), 'roof': (.2, .22, .26), 'leaf': (.1, .3, .08), 'hedge': (.1, .25, .08), 'foliage': (.15, .3, .1), 'grass': (.2, .35, .12), 'asphalt': (.12, .12, .13), 'car_': (.1, .2, .5), 'bark': (.25, .18, .12), 'glass': (.1, .15, .2), 'road_white': (.9, .9, .9), 'road_yellow': (.9, .8, .1)}
for m in bpy.data.materials:
    c = next((v for k, v in cols.items() if k in m.name), (.55, .52, .47))
    m.diffuse_color = (*c, 1)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.55, 0.65, 0.8)
for i, cs in enumerate(cams):
    p, l = [tuple(float(v) for v in t.split(',')) for t in cs.split(';')]
    cam = bpy.data.objects.new('c%d' % i, bpy.data.cameras.new('c%d' % i))
    sc.collection.objects.link(cam)
    cam.location = p
    cam.rotation_euler = (Vector(l) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 28; cam.data.clip_end = 600
    sc.camera = cam
    sc.render.filepath = os.path.join(out, 'view%d.png' % i)
    bpy.ops.render.render(write_still=True)
