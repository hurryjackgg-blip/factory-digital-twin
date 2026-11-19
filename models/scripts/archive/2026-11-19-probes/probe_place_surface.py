# -*- coding: utf-8 -*-
"""只读探测 11：加工段前左角（x -10.3..-9.0, y 1.15..1.75）的承接面清单。

列出 bbox 顶面 z 0.85~1.20、水平面积 >0.02 的部件，按“离机械臂基座距离”排序，
并给出中心点、到 O2 的距离（判断可达），用于最终选定放件点。只读。
"""
import bpy
import json
from mathutils import Vector

J2 = bpy.data.objects.get("CHX3_J2_BOOM")
O2 = J2.matrix_world.translation.copy() if J2 else Vector((-10.05, -0.6, 0.96))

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
    if not (0.85 <= z1 <= 1.20):
        continue
    if not (x0 >= -10.3 and x1 <= -9.0 and y0 >= 1.10 and y1 <= 1.80):
        continue
    area = (x1 - x0) * (y1 - y0)
    if area < 0.015:
        continue
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    d = Vector((cx - O2.x, cy - O2.y, z1 - O2.z)).length
    rows.append({"n": o.name, "bb": [round(v, 3) for v in (x0, x1, y0, y1, z0, z1)],
                 "area": round(area, 3), "c": [round(cx, 3), round(cy, 3), round(z1, 3)],
                 "dist_from_O2": round(d, 3)})
rows.sort(key=lambda r: (r["dist_from_O2"]))
print(json.dumps({"O2": [round(v, 3) for v in O2], "rows": rows[:25]},
                 ensure_ascii=False, indent=1))
