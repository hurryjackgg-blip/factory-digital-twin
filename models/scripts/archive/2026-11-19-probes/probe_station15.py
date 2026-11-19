# -*- coding: utf-8 -*-
"""只读探测 13：料仓工位 15 内（x -9.32..-9.07, y -2.30..-2.05, z 0.88..1.35）
到底有哪些实体，判断仓内是否已有“工件”可复用/需避让。只读。
"""
import bpy
import json
from mathutils import Vector

X0, X1 = -9.32, -9.07
Y0, Y1 = -2.30, -2.05
Z0, Z1 = 0.88, 1.40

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
    if x1 < X0 or x0 > X1 or y1 < Y0 or y0 > Y1 or z1 < Z0 or z0 > Z1:
        continue
    rows.append({"n": o.name,
                 "bb": [round(v, 3) for v in (x0, x1, y0, y1, z0, z1)],
                 "vol_i": round((x1 - x0) * (y1 - y0) * (z1 - z0), 4)})
rows.sort(key=lambda r: -r["vol_i"])
print(json.dumps({"region": [X0, X1, Y0, Y1, Z0, Z1], "n": len(rows), "rows": rows[:25]},
                 ensure_ascii=False, indent=1))
