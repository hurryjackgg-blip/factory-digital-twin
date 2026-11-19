# Trim the hall to the left of CUT on world X:
#   1) delete every mesh object that sits right of the cut,
#   2) clamp full-length slabs / beams / pipe runs to the cut plane,
#   3) move the gable end wall onto the cut so the hall stays closed.
# Does NOT save the .blend. Writes an audit JSON next to the previews.
#
# WARNING for this bridge: never raise SystemExit / sys.exit here, it kills Blender.
import bpy
import json
import os
import re
from mathutils import Vector

DRY_RUN = False
CUT = 11.81
STICK_ALLOW = 0.15
SPAN_STRUCT = 18.0
STRUCT_NAMES = {
    "厂房基础地坪", "完整环氧地坪", "完整屋面防水层", "屋面女儿墙", "檐沟",
    "纵向联系梁", "人员疏散通道", "通道边线", "地坪切缝", "室外装卸硬化地坪",
    "后侧检修散水", "主干电缆", "压缩空气环网", "消防喷淋干管", "镀锌通风主风管",
    "梯式桥架侧边",
}
NEVER_TOUCH = {"Studio ground"}
END_WALL = "后端山墙"
OUTDIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\right_cut"


def base_name(n):
    return re.sub(r"\.\d{3}$", "", n)


def wbox(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    return mn, mx


def make_plan():
    to_delete, to_clamp, audit = [], [], []
    end_wall = None
    geom_types = {'MESH', 'CURVE', 'SURFACE', 'FONT'}
    for o in list(bpy.data.objects):
        if o.type not in geom_types or o.name in NEVER_TOUCH:
            continue
        mn, mx = wbox(o)
        bn = base_name(o.name)
        span = mx.x - mn.x
        is_struct = (span > SPAN_STRUCT) or (bn in STRUCT_NAMES)
        if bn == END_WALL:
            end_wall = o
            continue
        act = "keep"
        if is_struct:
            if mn.x > CUT:
                act = "delete"
            elif mx.x > CUT:
                act = "clamp"
        else:
            center = 0.5 * (mn.x + mx.x)
            if center > CUT or mx.x > CUT + STICK_ALLOW:
                act = "delete"
        if act == "delete":
            to_delete.append(o)
        elif act == "clamp":
            to_clamp.append(o)
        if act != "keep":
            audit.append({"name": o.name, "action": act,
                          "coll": ",".join(c.name for c in o.users_collection),
                          "x": [round(mn.x, 3), round(mx.x, 3)],
                          "y": [round(mn.y, 3), round(mx.y, 3)],
                          "z": [round(mn.z, 3), round(mx.z, 3)]})
    return to_delete, to_clamp, end_wall, audit


def equipment_max_x():
    xs = []
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        if any(c.name.startswith(("CAD |", "Continuous")) for c in o.users_collection):
            xs.append(wbox(o)[1].x)
    return max(xs) if xs else 0.0


if bpy.context.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

to_delete, to_clamp, end_wall, audit = make_plan()

print("=== plan ===")
print("cut plane x = %.2f" % CUT)
print("objects right of cut      : %d" % len(to_delete))
print("full-length objects clamp : %d" % len(to_clamp))
print("clamped names: %s" % ", ".join(sorted(o.name for o in to_clamp)))
print("equipment max x (kept)    : %.2f" % equipment_max_x())
by_coll = {}
for a in audit:
    if a["action"] == "delete":
        by_coll[a["coll"]] = by_coll.get(a["coll"], 0) + 1
print("deleted per collection (plan):")
for k in sorted(by_coll, key=lambda k: -by_coll[k]):
    print("  %-40s %d" % (k, by_coll[k]))

if DRY_RUN:
    print("DRY RUN - nothing changed")
else:
    del_names = set(o.name for o in to_delete)
    for o in to_delete:
        try:
            bpy.data.objects.remove(o, do_unlink=True)
        except Exception as e:
            print("  failed to remove %s: %s" % (o.name, e))
    print("deleted meshes: %d" % len(to_delete))

    n_empty = 0
    progress = True
    while progress:
        progress = False
        for o in list(bpy.data.objects):
            if o.type != 'EMPTY' or o.name in del_names:
                continue
            mn, mx = wbox(o)
            kids = [c.name for c in o.children_recursive]
            if 0.5 * (mn.x + mx.x) > CUT and all(k in del_names for k in kids):
                del_names.add(o.name)
                bpy.data.objects.remove(o, do_unlink=True)
                n_empty += 1
                progress = True
    print("deleted empties: %d" % n_empty)

    for o in to_clamp:
        if o.name not in bpy.data.objects:
            continue
        mw = o.matrix_world.copy()
        mwi = mw.inverted()
        if o.data.users > 1:
            o.data = o.data.copy()
        moved = 0
        for v in o.data.vertices:
            w = mw @ v.co
            if w.x > CUT:
                w.x = CUT
                v.co = mwi @ w
                moved += 1
        o.data.update()
        print("  clamped %-24s verts=%d" % (o.name, moved))

    if end_wall is not None and end_wall.name in bpy.data.objects:
        mn, mx = wbox(end_wall)
        dx = CUT - mx.x
        end_wall.location.x += dx
        bpy.context.view_layer.update()
        mn2, mx2 = wbox(end_wall)
        print("end wall '%s' moved dx=%.3f -> x %.2f..%.2f" % (end_wall.name, dx, mn2.x, mx2.x))
    else:
        print("WARNING: end wall not found")

    bpy.context.view_layer.update()
    gmn = Vector((1e9, 1e9, 1e9))
    gmx = Vector((-1e9, -1e9, -1e9))
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name in NEVER_TOUCH:
            continue
        mn, mx = wbox(o)
        for i in range(3):
            gmn[i] = min(gmn[i], mn[i])
            gmx[i] = max(gmx[i], mx[i])
    print("=== after ===")
    print("objects=%d meshes=%d" % (len(bpy.data.objects),
                                   sum(1 for o in bpy.data.objects if o.type == 'MESH')))
    print("scene bbox x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f"
          % (gmn.x, gmx.x, gmn.y, gmx.y, gmn.z, gmx.z))
    os.makedirs(OUTDIR, exist_ok=True)
    with open(os.path.join(OUTDIR, "trim_audit.json"), "w", encoding="utf-8") as f:
        json.dump({"cut_x": CUT, "objects": audit}, f, ensure_ascii=False, indent=1)
    print("audit written to trim_audit.json")
