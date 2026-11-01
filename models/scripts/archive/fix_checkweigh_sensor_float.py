# -*- coding: utf-8 -*-
"""删除 CHECKWEIGH 剔除口因挡块/销被移除而悬空的光电传感器块。

- `CHECKWEIGH_001__metal_1e2226` 块 [3.631,-0.330,0.781]~[3.649,-0.300,0.799]
- `CHECKWEIGH_001__glass_c0392b` 块 [3.634,-0.304,0.784]~[3.646,-0.298,0.796]

两块都无动画；入口侧同组传感器（x≈2.75）保留。幂等。
"""
import bpy
import bmesh

TARGETS = {
    "CHECKWEIGH_001__metal_1e2226": (3.62, 3.66, -0.34, -0.29, 0.77, 0.81),
    "CHECKWEIGH_001__glass_c0392b": (3.62, 3.66, -0.31, -0.29, 0.77, 0.81),
}

for name, (xa, xb, ya, yb, za, zb) in TARGETS.items():
    o = bpy.data.objects.get(name)
    if o is None:
        print("missing", name)
        continue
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
        if (xa <= lo[0] and hi[0] <= xb and ya <= lo[1] and hi[1] <= yb
                and za <= lo[2] and hi[2] <= zb):
            n += 1
            to_del.extend(grp)
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="VERTS")
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    print(f"{name}: removed {n} blocks, faces now {len(o.data.polygons)}")

bpy.context.view_layer.update()
