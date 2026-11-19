# -*- coding: utf-8 -*-
"""只读探测 8：带物体名的顶面高度图（加工段近臂侧）。

网格 0.1 m，每格记录“最高顶点（z<1.6）”的物体名简称与 z。
用于判断哪台设备/哪条滚道在哪个位置，从而选定放件点。只读。
"""
import bpy
import json

X0, X1, Y0, Y1, STEP, ZMAX = -10.5, -8.4, 0.9, 1.9, 0.1, 1.6
NX = int(round((X1 - X0) / STEP))
NY = int(round((Y1 - Y0) / STEP))
cell = [[None] * NX for _ in range(NY)]

for o in bpy.data.objects:
    if o.type != "MESH" or not o.data:
        continue
    mw = o.matrix_world
    nm = o.name
    for v in o.data.vertices:
        p = mw @ v.co
        if p.z > ZMAX or p.z < 0.02:
            continue
        if not (X0 <= p.x < X1 and Y0 <= p.y < Y1):
            continue
        ix = int((p.x - X0) / STEP)
        iy = int((p.y - Y0) / STEP)
        cur = cell[iy][ix]
        if cur is None or p.z > cur[0]:
            cell[iy][ix] = (p.z, nm)

lines = []
for iy in range(NY - 1, -1, -1):
    y = Y0 + (iy + 0.5) * STEP
    parts = []
    for ix in range(NX):
        c = cell[iy][ix]
        if c is None:
            parts.append(".........@-.")
        else:
            parts.append("%02d%s" % (int(round(c[0] * 100)), c[1][:5]))
    lines.append("y%.2f | %s" % (y, " ".join(parts)))
lines.append("      |" + "".join(" %-8.1f " % (X0 + (ix + 0.5) * STEP) for ix in range(NX)))

print(json.dumps({"map": "\n".join(lines)}, ensure_ascii=False))
