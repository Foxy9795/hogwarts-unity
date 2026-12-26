import bpy, sys
src = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
for m in bpy.data.materials:
    bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.use_nodes else None
    if bsdf:
        bc = bsdf.inputs['Base Color']
        img = next((l.from_node.image.name for l in bc.links if l.from_node.type == 'TEX_IMAGE'), None)
        print('MAT', m.name, [round(x, 2) for x in bc.default_value[:3]], 'tex', img, 'metal', round(bsdf.inputs['Metallic'].default_value, 2), 'rough', round(bsdf.inputs['Roughness'].default_value, 2))
