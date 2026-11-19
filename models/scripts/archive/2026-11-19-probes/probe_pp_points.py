# -*- coding: utf-8 -*-
"""只读探测 2：取放点位精化。

A) 夹爪组（CHK-3）的零件清单与 bbox —— 判断是否有可动左右爪
B) 料仓最近工位上的“工件”实体（载盘上顶面 + 盘上物体）
C) 加工部分（CAD_assembly）靠臂侧的水平承接面：筛出 z 顶面在 0.55~1.25、
   平面厚度 < 0.12、y 在 0.4~2.4 的部件，按 y 排序
D) CAD_assembly 内部名为 Conveyor 的物体及其子件（判断是不是加工段输送带）
不写文件、不调用 sys.exit。
"""
import bpy
import json
from mathutils import Vector

out = {}
VL = bpy.context.view_layer
VL.update()


def bb(o):
    if o.type != "MESH" or not o.data:
        return None
    mw = o.matrix_world
    xs, ys, zs = [], [], []
    for v in o.data.vertices:
        p = mw @ v.co
        xs.append(p.x); ys.append(p.y); zs.append(p.z)
    return [min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)]


def bbr(o):
    b = bb(o)
    return [round(v, 3) for v in b] if b else None


# ---------- A 夹爪 ----------
WR = bpy.data.objects.get("CHX3_J6_WRIST")
g = []
if WR:
    for d in WR.children_recursive:
        if d.type == "MESH" and d.data and d.name.startswith("CHK-3"):
            g.append({"n": d.name, "bb": bbr(d)})
out["gripper_parts"] = g
out["wrist_children"] = [c.name for c in WR.children] if WR else None

# ---------- B 料仓最近工位 ----------
res = []
for i in (8, 7, 15, 14):
    o = bpy.data.objects.get("Magazine_Carrier_%d" % i)
    if not o:
        continue
    kids = []
    for c in o.children_recursive:
        if c.type != "MESH" or not c.data:
            continue
        b = bbr(c)
        if b:
            kids.append({"n": c.name, "bb": b})
    # 只留尺寸像工件的（>=30mm 且 <400mm）
    keep = [k for k in kids
            if (k["bb"][1] - k["bb"][0]) > 0.03 and (k["bb"][1] - k["bb"][0]) < 0.4]
    keep.sort(key=lambda k: -k["bb"][5])
    res.append({"carrier": o.name, "n_children": len(kids), "top_parts": keep[:8]})
out["carriers_detail"] = res

# ---------- C 加工侧承接面 ----------
asm = bpy.data.objects.get("CAD_assembly")
cands = []
if asm:
    for c in asm.children_recursive:
        if c.type != "MESH" or not c.data:
            continue
        b = bb(c)
        if not b:
            continue
        x0, x1, y0, y1, z0, z1 = b
        if not (0.35 <= y1 and y0 <= 2.45 and -10.6 <= x1 and x0 <= -8.3):
            continue
        if not (0.5 <= z1 <= 1.3):
            continue
        flat = (z1 - z0) < 0.12
        width = min(x1 - x0, y1 - y0)
        if flat and width > 0.05:
            cands.append({"n": c.name, "bb": [round(v, 3) for v in b],
                          "thick": round(z1 - z0, 3)})
cands.sort(key=lambda d: (d["bb"][4], d["bb"][2]))
out["place_surfaces"] = cands[:40]

# ---------- D Conveyor ----------
conv = None
if asm:
    for c in asm.children_recursive:
        if c.name == "Conveyor" or c.name.startswith("Conveyor"):
            kids = []
            for d in c.children_recursive:
                if d.type == "MESH":
                    kids.append({"n": d.name, "bb": bbr(d)})
            kids.sort(key=lambda k: k["bb"][4] if k["bb"] else 0)
            conv = {"name": c.name, "bb": bbr(c), "parent": c.parent.name if c.parent else None,
                    "children": kids[:25], "n_children": len(kids)}
out["conveyor"] = conv

print(json.dumps(out, ensure_ascii=False, indent=1))
