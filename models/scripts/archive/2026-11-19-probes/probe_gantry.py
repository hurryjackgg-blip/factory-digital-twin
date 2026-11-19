# Probe: locate the gantry / hoist assembly by name. Read-only.
import bpy
from mathutils import Vector

KEYS = ["龙门", "龍門", "吊", "起重", "行吊", "天车", "悬臂", "悬挂", "提升", "滑车", "电动葫芦",
        "gantry", "Gantry", "hoist", "Hoist", "crane", "Crane"]


def wbox(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    return mn, mx


hits = []
for o in bpy.data.objects:
    low = o.name
    if any(k in low for k in KEYS):
        mn, mx = wbox(o)
        hits.append((o.name, o.type, ",".join(c.name for c in o.users_collection),
                     mn, mx, o.parent.name if o.parent else "-"))

print("=== name hits: %d ===" % len(hits))
for n, t, coll, mn, mx, par in sorted(hits):
    print("  %-34s %-7s parent=%-22s x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f  [%s]"
          % (n[:34], t, par[:22], mn.x, mx.x, mn.y, mx.y, mn.z, mx.z, coll[:40]))

print("=== collections matching 吊/龙门/设备机构 ===")
for c in bpy.data.collections:
    if any(k in c.name for k in ("吊", "龙门", "机构动作", "Extension")):
        objs = list(c.all_objects) if hasattr(c, "all_objects") else list(c.objects)
        print("  [%s] objects=%d (recursive %d)" % (c.name, len(c.objects), len(objs)))
        for o in objs[:40]:
            print("     ", o.name, o.type)
