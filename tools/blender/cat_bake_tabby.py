"""Bake a believable mackerel-tabby coat onto the user's generated cat (Incoming/cat_raw/base.obj) using 3D (object-space) stripes so they wrap
round the body, keep the model's fine fur luminance detail, remove the baked orange light, and write Assets/Art/Textures/cat_gen/cat_gen_diff.png.
  blender -b -P tools/blender/cat_bake_tabby.py
Then run tools/blender/import_cat.py to re-export the FBX."""
import os, math
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
SRC = os.path.join(ROOT, 'Incoming', 'cat_raw')
OUT = os.path.join(ROOT, 'Assets', 'Art', 'Textures', 'cat_gen', 'cat_gen_diff.png')
RES = 2048

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=os.path.join(SRC, 'base.obj'))
ob = next(o for o in bpy.data.objects if o.type == 'MESH')
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 4
sc.cycles.bake_type = 'EMIT'

mat = bpy.data.materials.new('tabby')
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial')
emit = nt.nodes.new('ShaderNodeEmission')
nt.links.new(emit.outputs[0], out.inputs[0])

texc = nt.nodes.new('ShaderNodeTexCoord')
mapping = nt.nodes.new('ShaderNodeMapping')
mapping.inputs['Scale'].default_value = (1.0, 1.0, 1.0)
nt.links.new(texc.outputs['Object'], mapping.inputs['Vector'])

# warped coordinates -> stripes across the torso (mackerel): bands along the body's long axis, broken by noise
noise_w = nt.nodes.new('ShaderNodeTexNoise')
noise_w.inputs['Scale'].default_value = 3.2
noise_w.inputs['Detail'].default_value = 4.0
nt.links.new(mapping.outputs[0], noise_w.inputs['Vector'])
vmath = nt.nodes.new('ShaderNodeVectorMath')
vmath.operation = 'ADD'
nt.links.new(mapping.outputs[0], vmath.inputs[0])
scale_noise = nt.nodes.new('ShaderNodeVectorMath')
scale_noise.operation = 'SCALE'
scale_noise.inputs['Scale'].default_value = 0.35
nt.links.new(noise_w.outputs['Color'], scale_noise.inputs[0])
nt.links.new(scale_noise.outputs[0], vmath.inputs[1])
sep = nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(vmath.outputs[0], sep.inputs[0])
# stripes along Y (body length in this OBJ is Z/Y depending on import; use a wave on the sum of two axes so any orientation gets bands)
add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
nt.links.new(sep.outputs['Z'], add.inputs[0]); nt.links.new(sep.outputs['Y'], add.inputs[1])
mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 64.0
nt.links.new(add.outputs[0], mul.inputs[0])
wave = nt.nodes.new('ShaderNodeMath'); wave.operation = 'SINE'
nt.links.new(mul.outputs[0], wave.inputs[0])
ramp = nt.nodes.new('ShaderNodeMapRange')
ramp.inputs['From Min'].default_value = 0.35
ramp.inputs['From Max'].default_value = 0.85
nt.links.new(wave.outputs[0], ramp.inputs['Value'])
# break the stripes up with a second low-frequency noise so they fade out on belly/legs like real tabbies
noise_b = nt.nodes.new('ShaderNodeTexNoise')
noise_b.inputs['Scale'].default_value = 5.5
nt.links.new(mapping.outputs[0], noise_b.inputs['Vector'])
brk = nt.nodes.new('ShaderNodeMapRange')
brk.inputs['From Min'].default_value = 0.38
brk.inputs['From Max'].default_value = 0.62
nt.links.new(noise_b.outputs['Fac'], brk.inputs['Value'])
mix_s = nt.nodes.new('ShaderNodeMath'); mix_s.operation = 'MULTIPLY'
nt.links.new(ramp.outputs[0], mix_s.inputs[0]); nt.links.new(brk.outputs[0], mix_s.inputs[1])

# ticked ground colour from a fine noise, tinted from the original texture's luminance detail
orig = nt.nodes.new('ShaderNodeTexImage')
orig.image = bpy.data.images.load(os.path.join(SRC, 'texture_diffuse.png'))
bw = nt.nodes.new('ShaderNodeRGBToBW')
nt.links.new(orig.outputs[0], bw.inputs[0])
detail = nt.nodes.new('ShaderNodeMapRange')
detail.inputs['From Min'].default_value = 0.05
detail.inputs['From Max'].default_value = 0.85
detail.inputs['To Min'].default_value = 0.55
detail.inputs['To Max'].default_value = 1.15
nt.links.new(bw.outputs[0], detail.inputs['Value'])
ground_c = nt.nodes.new('ShaderNodeRGB'); ground_c.outputs[0].default_value = (0.20, 0.145, 0.095, 1)
dark_c = nt.nodes.new('ShaderNodeRGB'); dark_c.outputs[0].default_value = (0.034, 0.026, 0.02, 1)
mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'
nt.links.new(mix_s.outputs[0], mixc.inputs['Factor'])
nt.links.new(ground_c.outputs[0], mixc.inputs['A'])
nt.links.new(dark_c.outputs[0], mixc.inputs['B'])
fur = nt.nodes.new('ShaderNodeMix'); fur.data_type = 'RGBA'; fur.blend_type = 'MULTIPLY'
fur.inputs['Factor'].default_value = 1.0
nt.links.new(mixc.outputs['Result'], fur.inputs['A'])
rep_c = nt.nodes.new('ShaderNodeCombineColor')
for i in range(3):
    nt.links.new(detail.outputs[0], rep_c.inputs[i])
nt.links.new(rep_c.outputs[0], fur.inputs['B'])
# cream bib / paws: where the ORIGINAL texture is clearly white and unsaturated
white = nt.nodes.new('ShaderNodeMapRange')
white.inputs['From Min'].default_value = 0.78
white.inputs['From Max'].default_value = 0.93
nt.links.new(bw.outputs[0], white.inputs['Value'])
cream_c = nt.nodes.new('ShaderNodeRGB'); cream_c.outputs[0].default_value = (0.30, 0.255, 0.20, 1)
mixw = nt.nodes.new('ShaderNodeMix'); mixw.data_type = 'RGBA'
nt.links.new(white.outputs[0], mixw.inputs['Factor'])
nt.links.new(fur.outputs['Result'], mixw.inputs['A'])
nt.links.new(cream_c.outputs[0], mixw.inputs['B'])
# very dark original areas (eyes, nose, mouth) stay dark
black = nt.nodes.new('ShaderNodeMapRange')
black.inputs['From Min'].default_value = 0.10
black.inputs['From Max'].default_value = 0.03
nt.links.new(bw.outputs[0], black.inputs['Value'])
dk = nt.nodes.new('ShaderNodeRGB'); dk.outputs[0].default_value = (0.012, 0.01, 0.009, 1)
mixk = nt.nodes.new('ShaderNodeMix'); mixk.data_type = 'RGBA'
nt.links.new(black.outputs[0], mixk.inputs['Factor'])
nt.links.new(mixw.outputs['Result'], mixk.inputs['A'])
nt.links.new(dk.outputs[0], mixk.inputs['B'])
nt.links.new(mixk.outputs['Result'], emit.inputs['Color'])

ob.data.materials.clear()
ob.data.materials.append(mat)
img = bpy.data.images.new('bake', RES, RES, alpha=False)
tn = nt.nodes.new('ShaderNodeTexImage')
tn.image = img
nt.nodes.active = tn
bpy.ops.object.bake(type='EMIT')
img.filepath_raw = OUT
img.file_format = 'PNG'
img.save()
print('baked tabby ->', OUT)
