# Remove the whole gantry robot assembly (龙门架机械臂) from the live scene:
#   rails / columns / feet / anchors  +  X carriage, Y bridge, Z axis, gripper, jaws.
# WARNING for this bridge: never raise SystemExit here, it kills Blender.
import bpy
import json
import os
import re
from mathutils import Vector

DRY_RUN = False
OUTDIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\gantry_removed"

# exact base names (before .001 suffix) that make up the gantry robot
TARGETS = {
    "Gantry_X_rail", "Gantry_column", "Gantry_foot", "Gantry_anchor",
    "Flow_Gantry_X", "Flow_Gantry_Y", "Flow_Gantry_Z",
    "X_slide_shoe", "Y_bridge",
    "Flow_Gripper", "Flow_Jaw_-1", "Flow_Jaw_1",
    "Gripper_body", "Gripper_finger", "Gripper_pad",
}


def base_name(n):
    return re.sub(r"\.\d{3}$", "", n)


def wbox(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    return mn, mx


if bpy.context.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

targets = []
audit = []
for o in bpy.data.objects:
    if base_name(o.name) in TARGETS:
        mn, mx = wbox(o)
        targets.append(o)
        audit.append({"name": o.name, "type": o.type,
                      "parent": o.parent.name if o.parent else None,
                      "coll": ",".join(c.name for c in o.users_collection),
                      "x": [round(mn.x, 3), round(mx.x, 3)],
                      "y": [round(mn.y, 3), round(mx.y, 3)],
                      "z": [round(mn.z, 3), round(mx.z, 3)]})

print("=== gantry robot parts found: %d ===" % len(targets))
by_base = {}
for a in audit:
    by_base[base_name(a["name"])] = by_base.get(base_name(a["name"]), 0) + 1
for k in sorted(by_base):
    print("  %-16s %d" % (k, by_base[k]))

# sanity: every part must live in the Continuous collection
bad = [a["name"] for a in audit if "Continuous" not in (a["coll"] or "")]
if bad:
    print("WARNING not in Continuous collection: %s" % bad)

shared = [o.name for o in targets if o.type == 'MESH' and o.data.users > 1]
if shared:
    print("NOTE shared mesh data (other users keep their mesh): %s" % shared)

deps = [o.name for o in targets for c in o.children if c.name not in
        {t.name for t in targets}]
if deps:
    print("WARNING children outside target set: %s" % deps)

if DRY_RUN:
    print("DRY RUN - nothing changed")
else:
    n_before = len(bpy.data.objects)
    for o in targets:
        try:
            bpy.data.objects.remove(o, do_unlink=True)
        except Exception as e:
            print("  failed %s: %s" % (o.name, e))
    bpy.context.view_layer.update()
    print("deleted: %d  objects %d -> %d"
          % (len(targets), n_before, len(bpy.data.objects)))

    # report leftovers whose name still looks gantry-ish
    left = [o.name for o in bpy.data.objects
            if any(k in o.name for k in ("Gantry", "gantry", "Gripper", "Jaw_"))]
    print("remaining gantry-ish names: %s" % (left or "none"))

    os.makedirs(OUTDIR, exist_ok=True)
    with open(os.path.join(OUTDIR, "gantry_removed_audit.json"), "w", encoding="utf-8") as f:
        json.dump({"parts": audit}, f, ensure_ascii=False, indent=1)
    print("audit written")
