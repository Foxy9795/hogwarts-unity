import bpy, sys, os
from mathutils import Vector
src = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
ext = os.path.splitext(src)[1].lower()
(bpy.ops.import_scene.gltf if ext in ('.glb', '.gltf') else bpy.ops.import_scene.fbx)(filepath=src)
bpy.context.view_layer.update()
allp = []
rows = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    allp += pts
    rows.append((o.name, lo, hi, len(o.data.vertices), o.parent.name if o.parent else None))
lo = Vector((min(p.x for p in allp), min(p.y for p in allp), min(p.z for p in allp))); hi = Vector((max(p.x for p in allp), max(p.y for p in allp), max(p.z for p in allp)))
print('ALL', [round(v, 2) for v in lo], [round(v, 2) for v in hi])
for n, l, h, vc, par in sorted(rows, key=lambda r: -r[3])[:int(sys.argv[-1]) if sys.argv[-1].isdigit() else 14]:
    c = (l + h) / 2
    print('P', n[:46], 'c', [round(v, 2) for v in c], 'size', [round(v, 2) for v in (h - l)], 'v', vc, 'parent', par)
