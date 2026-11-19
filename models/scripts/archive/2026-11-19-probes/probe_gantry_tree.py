# Probe: hierarchy of the Continuous collection + gantry subtrees. Read-only.
import bpy
from mathutils import Vector

def wbox(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    return mn, mx

c = None
for cand in bpy.data.collections:
    if cand.name.startswith("Continuous"):
        c = cand
        break
print("collection:", c.name if c else None)
print("=== members of Continuous collection: %d ===" % len(c.objects))
for o in sorted(c.objects, key=lambda x: x.name):
    mn, mx = wbox(o)
    print("  %-42s %-6s parent=%-20s kids=%d  x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f"
          % (o.name[:42], o.type, (o.parent.name if o.parent else "-")[:20], len(o.children),
             mn.x, mx.x, mn.y, mx.y, mn.z, mx.z))

print("=== subtree of gantry roots ===")
for root in ("Continuous_Process", "Flow_Gantry_X", "Flow_Gantry_Y", "Flow_Gantry_Z", "Crane_Trolley"):
    o = bpy.data.objects.get(root)
    if not o:
        print("  missing", root)
        continue
    kids = o.children_recursive
    print("  %s: type=%s children=%d" % (root, o.type, len(kids)))
    for k in kids:
        mn, mx = wbox(k)
        print("     %-38s %-6s x %.2f..%.2f z %.2f..%.2f" % (k.name[:38], k.type, mn.x, mx.x, mn.z, mx.z))

print("=== actions referencing gantry objects ===")
for act in bpy.data.actions:
    paths = set()
    try:
        fcs = list(act.fcurves)
    except Exception:
        fcs = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                fcs.extend(bag.fcurves)
    for fc in fcs:
        if any(k in fc.data_path for k in ("Gantry", "Crane")):
            paths.add(fc.data_path)
    if paths:
        print("  %-24s %d paths e.g. %s" % (act.name, len(paths), list(paths)[:2]))
