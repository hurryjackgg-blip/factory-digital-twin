# -*- coding: utf-8 -*-
"""PACKER 斜进料带：缩短 + 删掉穿管的旧侧导板（可重复运行）。

只做两件事：
1) 把 feed_belt 沿自身 0.64 rad 方向缩到 55%，上端停在 x≈4.00；
   已经是短带时跳过，不会二次缩短；
2) 删掉 M_STEEL2 里两片旧侧面导板（它们一直伸到 x4.14、穿进立管）。

支撑、短导板、进料口框、溜槽由：
    fix_packer_feed_support.py
立管窗口/底板槽由：
    fix_packer_tube_window.py + fix_packer_tube_window2.py
生成。本脚本不再创建任何新对象，避免和上面两个脚本重名冲突。

用法：
    python models\\scripts\\blender_bridge.py codefile models\\scripts\\fix_packer_feed_belt.py
"""
import bpy
import bmesh
from mathutils import Vector

belt = bpy.data.objects.get("feed_belt")
if belt is None:
    print("### 找不到 feed_belt")
    raise SystemExit

# 当前 bbox：已经是短带（上端 x≈4.00）就不再缩
xs = [(belt.matrix_world @ v.co).x for v in belt.data.vertices]
top_x = max(xs)
if top_x > 4.05:
    mw = belt.matrix_world
    L = Vector((3.840, -0.200, 0.767))
    d = Vector((0.290, 0.0, 0.216))
    dl2 = d.length_squared
    for v in belt.data.vertices:
        p = mw @ v.co
        t = (p - L).dot(d) / dl2
        t2 = t * 0.55
        v.co = v.co + mw.inverted().to_3x3() @ (d * (t2 - t))
    belt.data.update()
    print("### feed_belt 已缩短到 55%")
else:
    print("### feed_belt 已是短带，跳过缩短（top_x=%.3f）" % top_x)

# 删除旧侧面导板两个岛
metal = bpy.data.objects.get("PACKER_001__metal_b5c2c6")
if metal is None:
    print("### 找不到 PACKER_001__metal_b5c2c6")
    raise SystemExit

bm = bmesh.new()
bm.from_mesh(metal.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
bm.verts.ensure_lookup_table()
seen = set()
kill = []
for v in bm.verts:
    if v.index in seen:
        continue
    stack = [v]
    seen.add(v.index)
    comp = []
    while stack:
        c = stack.pop()
        comp.append(c)
        for e in c.link_edges:
            w = e.other_vert(c)
            if w.index not in seen:
                seen.add(w.index)
                stack.append(w)
    cos = [metal.matrix_world @ c.co for c in comp]
    lo = Vector((min(p.x for p in cos), min(p.y for p in cos),
                 min(p.z for p in cos)))
    hi = Vector((max(p.x for p in cos), max(p.y for p in cos),
                 max(p.z for p in cos)))
    # 旧导板：x 长 >0.25、z 高 >0.15、y 厚 <0.01、z 0.78~1.02
    if ((hi.x - lo.x) > 0.25 and (hi.z - lo.z) > 0.15
            and (hi.y - lo.y) < 0.02 and lo.z < 0.80 and hi.z > 1.00):
        kill.extend(comp)
if kill:
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    print("### 删除旧侧面导板顶点", len(kill))
else:
    print("### 旧侧面导板已不存在")
bm.to_mesh(metal.data)
bm.free()
metal.data.update()
bpy.context.view_layer.update()
print("### PACKER 斜进料带缩短/旧导板清理完成")
