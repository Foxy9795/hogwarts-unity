import bpy, sys
src = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
for o in bpy.data.objects:
    if o.type == 'MESH':
        counts = {}
        for p in o.data.polygons: counts[p.material_index] = counts.get(p.material_index, 0) + 1
        print('OBJ', o.name, [(i, (m.name if m else None), counts.get(i, 0)) for i, m in enumerate(o.data.materials)])
