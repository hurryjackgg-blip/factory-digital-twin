# Probe: what occupies the right (+X) end of the hall in the live scene.
# Read-only. Prints collection tree and bbox stats.
import bpy
from mathutils import Vector

def walk(coll, depth=0, max_depth=3):
    objs = [o for o in coll.objects]
    print("  " * depth + "[C] %s  objs=%d" % (coll.name, len(objs)))
    if depth < max_depth:
        for c in coll.children:
            walk(c, depth + 1, max_depth)

print("=== collection tree ===")
walk(bpy.context.scene.collection, 0, 2)

def world_bbox(o):
    if o.type not in {'MESH', 'CURVE', 'SURFACE', 'FONT'}:
        return None
    corners = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    mx = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    return mn, mx

# Global bbox of all mesh objects
gmn = Vector((1e9, 1e9, 1e9))
gmx = Vector((-1e9, -1e9, -1e9))
count = 0
for o in bpy.data.objects:
    bb = world_bbox(o)
    if not bb:
        continue
    count += 1
    mn, mx = bb
    for i in range(3):
        gmn[i] = min(gmn[i], mn[i])
        gmx[i] = max(gmx[i], mx[i])
print("=== global mesh bbox ===")
print("meshes=%d  min=(%.3f, %.3f, %.3f)  max=(%.3f, %.3f, %.3f)  size=(%.3f, %.3f, %.3f)"
      % (count, gmn.x, gmn.y, gmn.z, gmx.x, gmx.y, gmx.z,
         gmx.x - gmn.x, gmx.y - gmn.y, gmx.z - gmn.z))

# Histogram of max-X per object, 1 m bins, for objects whose max x > 20
print("=== objects with max x > 18, grouped by collection ===")
buckets = {}
for o in bpy.data.objects:
    bb = world_bbox(o)
    if not bb:
        continue
    mn, mx = bb
    if mx.x <= 18.0:
        continue
    key = ",".join(c.name for c in o.users_collection) or "<none>"
    d = buckets.setdefault(key, {"n": 0, "xmax": -1e9, "names": []})
    d["n"] += 1
    d["xmax"] = max(d["xmax"], mx.x)
    if len(d["names"]) < 12:
        d["names"].append("%s[%.2f..%.2f]" % (o.name, mn.x, mx.x))
for k in sorted(buckets, key=lambda k: -buckets[k]["xmax"]):
    d = buckets[k]
    print("  %s : n=%d  xmax=%.2f" % (k, d["n"], d["xmax"]))
    print("     sample: " + " | ".join(d["names"]))
