# Trim the hall: delete everything right of the cut plane, clamp full-length slabs/beams
# to the new end, and relocate the end wall to close the hall.
# Plain ASCII only. Does NOT save the .blend.
import bpy
import json
import os
import re
from mathutils import Vector

CUT = 11.81            # cut plane, world X (column line #5)
STICK_ALLOW = 0.15     # non-structural objects poking further than this past CUT get removed whole
SPAN_STRUCT = 18.0     # any object spanning more than this along X is treated as a full-length slab/run
STRUCT_NAMES = {
    "厂房基础地坪", "完整环氧地坪", "完整屋面防水层", "屋面女儿墙", "檐沟",
    "纵向联系梁", "人员疏散通道", "通道边线", "地坪切缝", "室外装卸硬化地坪",
    "后侧检修散水", "主干电缆", "压缩空气环网", "消防喷淋干管", "镀锌通风主风管",
    "梯式桥架侧边", "后端山墙",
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

def descendants(o, acc):
    for c in o.children:
        acc.add(c.name)
        descendants(c, acc)
    return acc

if bpy.context.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

meshes = []
for o in bpy.data.objects:
    if o.type in {'MESH', 'CURVE', 'SURFACE', 'FONT'} and o.name not in NEVER_TOUCH:
        meshes.append(o)

to_delete = []
to_clamp = []
records = []
for o in meshes:
    mn, mx = wbox(o)
    bn = base_name(o.name)
    span = mx.x - mn.x
    is_struct = (span > SPAN_STRUCT) or (bn in STRUCT_NAMES)
    if bn == END_WALL:
        continue  # handled separately
    if is_struct:
        if mn.x > CUT:
            to_delete.append(o)
        elif mx.x > CUT:
            to_clamp.append(o)
    else:
        center = 0.5 * (mn.x + mx.x)
        if center > CUT or (mx.x > CUT + STICK_ALLOW):
            to_delete.append(o)
    records.append({"name": o.name, "type": o.type,
                    "bx": [round(mn.x, 3), round(mx.x, 3)],
                    "by": [round(mn.y, 3), round(mx.y, 3)],
                    "bz": [round(mn.z, 3), round(mx.z, 3)],
                    "struct": is_struct,
                    "deleted": o in to_delete,
                    "clamped": o in to_clamp})

# --- empties: only delete when everything under them is going away ---
del_names = {o.name for o in to_delete}
empties_del = []
changed = True
while changed:
    changed = False
    for o in bpy.data.objects:
        if o.type != 'EMPTY' or o.name in {e.name for e in empties_del} or o.name in del_names:
            continue
        mn, mx = wbox(o)
        kids = descendants(o, set())
        if kid_all_deleted(kids, del_names):
            pass
        if (0.5 * (mn.x + mx.x)) > CUT and all(k in del_names for k in kids):
            empties_del.append(o)
            del_names.add(o.name)
            changed = True
