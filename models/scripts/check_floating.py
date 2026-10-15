# -*- coding: utf-8 -*-
"""悬空件检查器 —— 找出没有被支撑住的几何块。

为什么需要它：靠看包围盒（最低点/最高点）查不出悬空 —— 问题都在**零件之间的接缝**上。
曾经发生过：输送机的整片机架浮在支腿上方 55mm、电机安装板与立柱差 24mm、
每个状态指示灯都悬在安装面之上，这些用包围盒全是"正常"的。

判据：把每台设备的几何拆成连通块，从触地块出发按"包围盒相交"做可达性传播，
传不到的就是悬空件。

用法：
    blender --background --factory-startup --python check_floating.py

注意：必须调 view_layer.update() —— 否则 matrix_world 是陈旧的单位矩阵，
独立网格（滚筒/皮带/取料头）会被当成在原点，整个分析作废。
"""

import bpy
import bmesh
import os
import sys
from mathutils import Vector

sys.path.insert(0, r"C:\dev\factory-digital-twin\models\scripts")
import build_factory as BF  # noqa: E402

EPS = 0.002          # 2mm 容差：小于这个算接触
XY_TOL = 0.001       # 水平投影要有实际重叠


def mesh_islands(obj):
    """把一个网格拆成连通块，返回每块的世界坐标包围盒"""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    seen = set()
    boxes = []
    mw = obj.matrix_world
    for v in bm.verts:
        if v.index in seen:
            continue
        stack = [v]
        seen.add(v.index)
        cos = []
        while stack:
            cur = stack.pop()
            cos.append(mw @ cur.co)
            for e in cur.link_edges:
                o = e.other_vert(cur)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
        lo = Vector((min(c.x for c in cos), min(c.y for c in cos), min(c.z for c in cos)))
        hi = Vector((max(c.x for c in cos), max(c.y for c in cos), max(c.z for c in cos)))
        boxes.append((lo, hi))
    bm.free()
    return boxes


def overlap_xy(a, b):
    return (min(a[1].x, b[1].x) - max(a[0].x, b[0].x) > XY_TOL and
            min(a[1].y, b[1].y) - max(a[0].y, b[0].y) > XY_TOL)


def touches(a, b):
    """两块在三维上真的有实体接触/贯穿（不只是"上下相邻"）。

    用包围盒相交判断，而不是只判"顶面接底面" —— 线缆是由许多互相重叠的
    小圆柱拼成的，每段都是独立连通块，只有按"相交"才能沿链路串到机身。
    """
    return (min(a[1].x, b[1].x) - max(a[0].x, b[0].x) > XY_TOL and
            min(a[1].y, b[1].y) - max(a[0].y, b[0].y) > XY_TOL and
            min(a[1].z, b[1].z) - max(a[0].z, b[0].z) > -EPS)


def analyse(code, builders, line):
    """把整条线的设备都建在同一个场景里再分析 —— 压印机的下模是坐在
    输送机托板上的（跨资产支撑），单资产分析会误报。"""
    BF.wipe_scene()
    for b in builders:
        b(line).finalize()
    # 必须求值一次依赖图 —— 否则 matrix_world 是陈旧的单位矩阵，
    # 独立网格（滚筒/皮带/取料头等）会被当成在原点，整个分析作废
    bpy.context.view_layer.update()

    blocks = []
    for o in bpy.data.objects:
        if o.type == "MESH" and "deviceCode" in o.keys():
            for lo, hi in mesh_islands(o):
                blocks.append((lo, hi, o.name))

    # 触地块
    supported = set()
    for i, (lo, hi, _n) in enumerate(blocks):
        if lo.z <= EPS:
            supported.add(i)

    # 可达性传播：只要与某个已支撑块有实体接触，就算被支撑
    changed = True
    while changed:
        changed = False
        for i in range(len(blocks)):
            if i in supported:
                continue
            for j in supported:
                if i != j and touches(blocks[j], blocks[i]):
                    supported.add(i)
                    changed = True
                    break

    floating = [blocks[i] for i in range(len(blocks)) if i not in supported]
    print(f"\n=== {code} ===  连通块 {len(blocks)} 个，悬空 {len(floating)} 个")
    for lo, hi, name in sorted(floating, key=lambda b: -b[0].z)[:12]:
        print(f"   悬空: z {lo.z:.3f}~{hi.z:.3f}  "
              f"x {lo.x:.3f}~{hi.x:.3f}  y {lo.y:.3f}~{hi.y:.3f}   <- {name}")
    return len(floating)


def main():
    line1 = [BF.build_loader, BF.build_conveyor, BF.build_motor,
             BF.build_press, BF.build_vision, BF.build_cabinet]
    line2 = [BF.build_loader, BF.build_conveyor, BF.build_motor,
             BF.build_press, BF.build_punch, BF.build_vision, BF.build_cabinet]
    targets = [
        ("LINE_001 整线", line1, "LINE_001"),
        ("LINE_002 整线", line2, "LINE_002"),
    ]
    total = 0
    for code, builder, line in targets:
        total += analyse(code, builder, line)
    print(f"\n合计悬空块: {total}")


if __name__ == "__main__":
    main()
