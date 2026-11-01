# -*- coding: utf-8 -*-
"""删除 FEEDER 龙门架内侧立柱（吸头横移会撞到的那根）。

用户口径（第二十五轮补充）：「横移过程中不要撞到那根柱子上，可以把它删掉，
单根承重」。

目标：`FEEDER_001__metal_c2c6cb` 里 x≈-0.827、y±0.02、z0.553~1.05
的薄立柱（9 个独立面片 / 36 顶点）。外侧立柱 x≈-1.087 保留，
横移扫掠最小 x=-1.025，留 55 mm 间隙。

幂等：区域内找不到面片时直接跳过。
"""
import bpy
import bmesh
from mathutils import Vector

OBJ = "FEEDER_001__metal_c2c6cb"
# 立柱外廓实测 x -0.860~-0.820、y ±0.020（40×40 方管，内部分隔壁）
X0, X1 = -0.864, -0.816
Y0, Y1 = -0.025, 0.025
Z0, Z1 = 0.548, 1.056


def in_region(mn, mx):
    return (mn.x >= X0 and mx.x <= X1 and mn.y >= Y0 and mx.y <= Y1
            and mn.z >= Z0 and mx.z <= Z1)


def main():
    scene = bpy.context.scene
    prev_frame = scene.frame_current
    scene.frame_set(1)

    o = bpy.data.objects[OBJ]
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()

    seen = set()
    islands = []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack = [v]
        comp = []
        seen.add(v.index)
        while stack:
            x = stack.pop()
            comp.append(x)
            for e in x.link_edges:
                ov = e.other_vert(x)
                if ov.index not in seen:
                    seen.add(ov.index)
                    stack.append(ov)
        pts = [o.matrix_world @ x.co for x in comp]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        islands.append((comp, mn, mx))

    hits = [(c, mn, mx) for c, mn, mx in islands if in_region(mn, mx)]
    if not hits:
        print("区域内已无整岛（幂等，继续检查端盖）")
    else:
        verts = [v for c, _, _ in hits for v in c]
        print("删除前：%d 顶点 / %d 面；命中 %d 个岛 / %d 顶点" %
              (len(bm.verts), len(bm.faces), len(hits), len(verts)))
        bmesh.ops.delete(bm, geom=verts, context='VERTS')

    # 第二遍：立柱上下端盖是与大面焊接的三角面，按"面完全在区域内"再删一次，
    # 只删面不删点，避免影响已焊接的台面/横梁。
    caps = []
    for f in bm.faces:
        pts = [o.matrix_world @ v.co for v in f.verts]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        if in_region(mn, mx):
            caps.append(f)
    if caps:
        print("端盖补删：%d 面" % len(caps))
        bmesh.ops.delete(bm, geom=caps, context='FACES')
    bm.to_mesh(me)
    bm.free()
    me.update()
    print("删除后：%d 顶点 / %d 面" % (len(me.vertices), len(me.polygons)))

    # 复核：区域内不再有面片
    bm = bmesh.new()
    bm.from_mesh(me)
    left = 0
    for f in bm.faces:
        pts = [o.matrix_world @ v.co for v in f.verts]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        if in_region(mn, mx):
            left += 1
    bm.free()
    print("复核：区域内剩余面片 %d" % left)
    scene.frame_set(prev_frame)
    print("帧恢复 %d" % prev_frame)


main()
