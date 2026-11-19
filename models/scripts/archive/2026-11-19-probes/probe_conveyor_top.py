# -*- coding: utf-8 -*-
"""只读探测 12：定位加工段左端链板输送段（顶面 z≈1.05）的实体与精确顶面范围，
并计算从 O2 到若干候选落料点的距离（判断可达余量）。只读。
"""
import bpy
import json
from mathutils import Vector

J2 = bpy.data.objects.get("CHX3_J2_BOOM")
O2 = J2.matrix_world.translation.copy()
REACH = 2.241

rows = []
for o in bpy.data.objects:
    if o.type != "MESH" or not o.data:
        continue
    mw = o.matrix_world
    xs = []; ys = []; zs = []
    for v in o.data.vertices:
        p = mw @ v.co
        xs.append(p.x); ys.append(p.y); zs.append(p.z)
    if not xs:
        continue
    x0, x1, y0, y1, z0, z1 = min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)
    if not (1.00 <= z1 <= 1.09):
        continue
    if not (x1 >= -10.6 and x0 <= -9.6 and y1 >= 1.35 and y0 <= 2.05):
        continue
    rows.append({"n": o.name, "bb": [round(v, 3) for v in (x0, x1, y0, y1, z0, z1)]})
rows.sort(key=lambda r: -(r["bb"][1] - r["bb"][0]) * (r["bb"][3] - r["bb"][2]))

# 候选落料点（顶面 +0.06 抓取高度）
cands = []
for x in [-9.80, -9.90, -10.00, -10.10]:
    for y in [1.50, 1.58, 1.66, 1.74]:
        P = Vector((x, y, 1.05))
        d = (P - O2).length
        cands.append({"p": [x, y, 1.05], "d_O2": round(d, 3), "margin": round(REACH - d, 3)})
cands.sort(key=lambda c: -c["margin"])
print(json.dumps({"O2": [round(v, 3) for v in O2], "reach": REACH,
                  "top_objects": rows[:10], "cands": cands}, ensure_ascii=False, indent=1))
