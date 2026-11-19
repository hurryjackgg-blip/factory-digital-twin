# Probe: column grid + what lives beyond x=18 in the hall, to plan a right-end trim.
import bpy
from mathutils import Vector

def wbox(o):
    if o.type != 'MESH':
        return None
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs))),
            Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs))))

print("=== columns ===")
cols = []
for o in bpy.data.objects:
    if "框架柱" in o.name and o.type == 'MESH':
        bb = wbox(o)
        cols.append((round(bb[0].x, 2), round(bb[0].y, 2), o.name))
for c in sorted(cols):
    print("  x=%7.2f y=%7.2f  %s" % c)

print("=== distinct base names of objects with min x > 17 (right zone) ===")
import re
groups = {}
for o in bpy.data.objects:
    bb = wbox(o)
    if not bb:
        continue
    mn, mx = bb
    if mn.x <= 17.0:
        continue
    coll = ",".join(c.name for c in o.users_collection) or "<none>"
    base = re.sub(r"\.\d{3}$", "", o.name)
    key = (coll, base)
    d = groups.setdefault(key, {"n": 0, "xmin": 1e9, "xmax": -1e9})
    d["n"] += 1
    d["xmin"] = min(d["xmin"], mn.x)
    d["xmax"] = max(d["xmax"], mx.x)

for (coll, base) in sorted(groups, key=lambda k: (-groups[k]["n"])):
    d = groups[(coll, base)]
    print("  %-28s %-26s n=%4d  x %.2f..%.2f" % (coll[:28], base[:26], d["n"], d["xmin"], d["xmax"]))
print("total groups:", len(groups))

print("=== objects spanning the whole hall (min x < -10 and max x > 28) ===")
for o in bpy.data.objects:
    bb = wbox(o)
    if not bb:
        continue
    mn, mx = bb
    if mn.x < -10.0 and mx.x > 28.0:
        coll = ",".join(c.name for c in o.users_collection) or "<none>"
        print("  %-40s %-32s x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f"
              % (o.name[:40], coll[:32], mn.x, mx.x, mn.y, mx.y, mn.z, mx.z))
