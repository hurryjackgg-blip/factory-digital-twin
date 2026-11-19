# Probe: extents of the auxiliary-room collection and of the production equipment.
import bpy
from mathutils import Vector

def coll_bbox(coll, extra_leaves=True):
    objs = []
    stack = [coll]
    while stack:
        c = stack.pop()
        objs.extend(c.objects)
        stack.extend(c.children)
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    n = 0
    for o in objs:
        if o.type != 'MESH':
            continue
        cs = [o.matrix_world @ Vector(v) for v in o.bound_box]
        n += 1
        for i in range(3):
            mn[i] = min(mn[i], min(c[i] for c in cs))
            mx[i] = max(mx[i], max(c[i] for c in cs))
    return n, mn, mx

def show(name):
    c = bpy.data.collections.get(name)
    if not c:
        print("  missing:", name)
        return
    n, mn, mx = coll_bbox(c)
    print("  %-34s meshes=%4d  x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f"
          % (name, n, mn.x, mx.x, mn.y, mx.y, mn.z, mx.z))

print("=== hall sub-collections ===")
for c in bpy.data.collections:
    if c.name.startswith("Hall") or c.name.startswith("CAD |") or c.name.startswith("Continuous"):
        show(c.name)

print("=== flat list: 控制与配电附属用房 members grouped by 1 m X bin (mesh only) ===")
c = bpy.data.collections.get("Hall | 控制与配电附属用房")
if c:
    bins = {}
    for o in c.objects:
        if o.type != 'MESH':
            continue
        cs = [o.matrix_world @ Vector(v) for v in o.bound_box]
        x0 = min(p.x for p in cs); x1 = max(p.x for p in cs)
        bins.setdefault(int(x0 // 1), [0, []])
        bins[int(x0 // 1)][0] += 1
        if len(bins[int(x0 // 1)][1]) < 6:
            bins[int(x0 // 1)][1].append(o.name)
    for k in sorted(bins):
        print("  x>=%3d  n=%3d   %s" % (k, bins[k][0], ", ".join(bins[k][1])))
