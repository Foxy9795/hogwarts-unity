import bpy, sys, bmesh
src = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    me = o.data
    cnt = {}
    for p in me.polygons:
        cnt[p.material_index] = cnt.get(p.material_index, 0) + 1
    bm = bmesh.new(); bm.from_mesh(me)
    # connected islands of faces
    seen=set(); islands=0
    for f in bm.faces:
        if f.index in seen: continue
        islands+=1; stack=[f]; seen.add(f.index)
        while stack:
            c=stack.pop()
            for e in c.edges:
                for n in e.link_faces:
                    if n.index not in seen: seen.add(n.index); stack.append(n)
    print('MESH', o.name, 'verts', len(me.vertices), 'polys', len(me.polygons), 'islands', islands, 'per-material', {me.materials[k].name if k < len(me.materials) else k: v for k, v in cnt.items()})
