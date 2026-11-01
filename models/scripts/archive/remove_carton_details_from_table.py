# -*- coding: utf-8 -*-
"""删除 TABLE 货架上原本依附于 3 只周转箱的细节块（拆箱后暴露的悬空件）。

2026-10-31 拆箱后 check_line001 报 TABLE floating=9：
- `TABLE_001__metal_1e2226`：3 条箱顶压条（z1.367~1.370，x 与箱对齐）；
- `TABLE_001__painted_b99a6b`：3 条箱顶标签条（z1.366~1.370）；
- `TABLE_001__painted_e9eae7`：2 片箱侧标签（z1.210~1.290，y<-0.34）。

这些块只与箱子接触、不与货架相连（删箱后全部悬空），属于周转箱的附件。
本脚本按连通块 bbox 定位并删除，幂等。
"""
import bpy
import bmesh
from mathutils import Vector

TARGETS = [
    ("TABLE_001__metal_1e2226",
     lambda lo, hi: lo.z > 1.36 and 7.30 <= lo.x <= 8.40),
    ("TABLE_001__painted_b99a6b",
     lambda lo, hi: lo.z > 1.36 and 7.30 <= lo.x <= 8.40),
    ("TABLE_001__painted_e9eae7",
     lambda lo, hi: 1.20 < lo.z < 1.30 and lo.y < -0.34),
]

total = 0
for name, pred in TARGETS:
    o = bpy.data.objects.get(name)
    if o is None or o.type != "MESH":
        print("skip", name)
        continue
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bm.verts.ensure_lookup_table()
    seen = set()
    to_del = []
    mw = o.matrix_world
    n_blocks = 0
    for v in bm.verts:
        if v.index in seen:
            continue
        stack = [v]
        seen.add(v.index)
        group = []
        while stack:
            c = stack.pop()
            group.append(c)
            for e in c.link_edges:
                q = e.other_vert(c)
                if q.index not in seen:
                    seen.add(q.index)
                    stack.append(q)
        cos = [mw @ c.co for c in group]
        lo = Vector((min(p.x for p in cos), min(p.y for p in cos),
                     min(p.z for p in cos)))
        hi = Vector((max(p.x for p in cos), max(p.y for p in cos),
                     max(p.z for p in cos)))
        if pred(lo, hi):
            n_blocks += 1
            to_del.extend(group)
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="VERTS")
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    print(f"{name}: removed {n_blocks} blocks, faces now {len(o.data.polygons)}")
    total += n_blocks

bpy.context.view_layer.update()
print(f"=== removed {total} carton detail blocks from TABLE ===")
