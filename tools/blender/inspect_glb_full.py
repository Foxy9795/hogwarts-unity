import bpy, sys
from mathutils import Vector
src = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
bpy.context.view_layer.update()
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
print('ARM', arm.name, 'scale', tuple(round(v, 3) for v in arm.scale), 'rot', tuple(round(v, 2) for v in arm.rotation_euler), 'parent', arm.parent.name if arm.parent else None)
for o in bpy.data.objects:
    if o.type == 'MESH':
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        mats = []
        for m in o.data.materials:
            bc = None; tex = None
            if m and m.use_nodes:
                b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if b:
                    bc = [round(x, 2) for x in b.inputs['Base Color'].default_value[:3]]
                    l = next((l for l in b.inputs['Base Color'].links if l.from_node.type == 'TEX_IMAGE'), None)
                    tex = l.from_node.image.name if l and l.from_node.image else None
                    al = b.inputs['Alpha'].default_value
            mats.append((m.name if m else None, bc, tex, m.blend_method if m else None))
        print('MESH', o.name, 'z', round(lo.z, 2), round(hi.z, 2), 'x', round(lo.x, 2), round(hi.x, 2), 'mats', mats, 'parent', o.parent.name if o.parent else None)
print('BONES', [b.name for b in arm.data.bones])
