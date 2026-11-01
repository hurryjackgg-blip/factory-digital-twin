# -*- coding: utf-8 -*-
"""删除 CHECKWEIGH 剔除口挡住纸片路径的两个连通块。

- `[3.555,-0.39,0.70]~[3.605,-0.27,0.78]`（8 顶点长方体）
- `[3.556,-0.385,0.75]~[3.604,-0.385..0.80]`（28 顶点传感器座）

两者都在推杆 -y 侧、纸片从带面被推向回收盒的路径上。用户要求把纸片推下，
这两块保留会挡路。幂等：删除后重跑不再匹配。
"""
import bpy
import bmesh
from mathutils import Vector

NAME = "CHECKWEIGH_001__metal_b5c2c6"


def hit(lo, hi):
    old = (3.54 <= lo[0] <= 3.57 and hi[0] <= 3.61
           and -0.40 <= lo[1] <= -0.37 and hi[1] <= -0.26
           and 0.68 <= lo[2] <= 0.76)
    pin = (3.62 <= lo[0] <= 3.64 and hi[0] <= 3.66
           and -0.34 <= lo[1] <= -0.32 and hi[1] <= -0.30
           and 0.74 <= lo[2] <= 0.76)
    return old or pin


o = bpy.data.objects.get(NAME)
if o is None:
    print("missing", NAME)
else:
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bm.verts.ensure_lookup_table()
    seen = set()
    to_del = []
    n = 0
    mw = o.matrix_world
    for v in bm.verts:
        if v.index in seen:
            continue
        stack = [v]
        seen.add(v.index)
        grp = []
        while stack:
            c = stack.pop()
            grp.append(c)
            for e in c.link_edges:
                q = e.other_vert(c)
                if q.index not in seen:
                    seen.add(q.index)
                    stack.append(q)
        cos = [mw @ c.co for c in grp]
        lo = [min(p[i] for p in cos) for i in range(3)]
        hi = [max(p[i] for p in cos) for i in range(3)]
        if hit(lo, hi):
            n += 1
            to_del.extend(grp)
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="VERTS")
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    print(f"removed {n} blocks, faces now {len(o.data.polygons)}")

bpy.context.view_layer.update()
