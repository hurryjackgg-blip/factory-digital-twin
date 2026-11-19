# -*- coding: utf-8 -*-
"""只读探测 4：加工侧靠臂区域（x -10.6..-8.0, y 0.4..2.3）顶面高度图。

把该区域所有网格顶点按 0.1 m 网格取“每格最高 z（<1.6）”，输出文本高度图，
用于判断加工段进料滚道/接料面的实际顶面高度与范围。只读。
"""
import bpy
import json

X0, X1 = -10.6, -8.0
Y0, Y1 = 0.4, 2.3
STEP = 0.1
NX = int(round((X1 - X0) / STEP))
NY = int(round((Y1 - Y0) / STEP))
ZMAX = 1.6
grid = [[None] * NX for _ in range(NY)]

for o in bpy.data.objects:
    if o.type != "MESH" or not o.data:
        continue
    mw = o.matrix_world
    for v in o.data.vertices:
        p = mw @ v.co
        if p.z > ZMAX or p.z < 0.02:
            continue
        if not (X0 <= p.x < X1 and Y0 <= p.y < Y1):
            continue
        ix = int((p.x - X0) / STEP)
        iy = int((p.y - Y0) / STEP)
        cur = grid[iy][ix]
        if cur is None or p.z > cur:
            grid[iy][ix] = p.z

lines = []
lines.append("x: %.1f .. %.1f (1 col = %.2f m), y rows %.1f -> %.1f" % (X0, X1, STEP, Y1, Y0))
for iy in range(NY - 1, -1, -1):
    y = Y0 + (iy + 0.5) * STEP
    cells = []
    for ix in range(NX):
        z = grid[iy][ix]
        cells.append(".." if z is None else "%02d" % int(round(z * 100 / 10)))
    lines.append("y%5.2f | %s" % (y, " ".join(cells)))
hdr = ["      |"] + ["%2d" % int(round(X0 + (ix + 0.5) * STEP)) for ix in range(0, NX, 5)]
lines.append("       " + "  ".join(str(int(round(X0 + (ix + 0.5) * STEP))) for ix in range(NX)))

out = {"legend": "cell = round(top_z*100/10), .. = 无几何", "map": "\n".join(lines)}
print(json.dumps(out, ensure_ascii=False))
