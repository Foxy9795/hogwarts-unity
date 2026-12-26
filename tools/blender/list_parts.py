import bpy, sys, os
from mathutils import Vector
src = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
rows = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (lo + hi) / 2; sz = hi - lo
    rows.append((o.name, [round(v, 2) for v in c], [round(v, 2) for v in sz], len(o.data.vertices)))
for r in rows:
    if any(k in r[0].lower() for k in ('wheel', 'rim', 'tire', 'tyre', 'disc', 'rotor', 'hub')) or r[3] > 4000:
        print('PART', r)
print('TOTAL', len(rows))
