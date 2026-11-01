# -*- coding: utf-8 -*-
"""包装装箱演示只读检查：DEMO_bag / DEMO_carton / 翻板 全帧 BVH 相交。

用法：
    python models\\scripts\\blender_bridge.py codefile models\\scripts\\check_packaging_cartons.py

只读：不删除、不新建、不保存。
"""
import bpy
from mathutils.bvhtree import BVHTree

PAIRS = [
    ("DEMO_bag_0", "DEMO_carton_0"),
    ("DEMO_bag_0", "DEMO_carton_0_flap"),
    ("DEMO_bag_1", "DEMO_carton_1"),
    ("DEMO_bag_1", "DEMO_carton_1_flap"),
    ("DEMO_carton_0", "DEMO_carton_1"),
]

sc = bpy.context.scene


def bvh(o, dg):
    oe = o.evaluated_get(dg)
    me = oe.to_mesh()
    mw = oe.matrix_world
    tree = BVHTree.FromPolygons(
        [mw @ v.co for v in me.vertices],
        [tuple(p.vertices) for p in me.polygons],
        all_triangles=False)
    oe.to_mesh_clear()
    return tree


print("=== carton/bag BVH check, frames %d~%d ===" %
      (sc.frame_start, sc.frame_end))
total_hits = 0
for fr in range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(fr)
    dg = bpy.context.evaluated_depsgraph_get()
    hits = []
    for a, b in PAIRS:
        oa = bpy.data.objects.get(a)
        ob = bpy.data.objects.get(b)
        if oa is None or ob is None:
            continue
        sa = max(oa.matrix_world.to_scale())
        sb = max(ob.matrix_world.to_scale())
        if sa < 0.01 or sb < 0.01:
            continue
        n = len(bvh(oa, dg).overlap(bvh(ob, dg)))
        if n:
            hits.append(f"{a[5:]}x{b[5:]}:{n}")
    if hits:
        total_hits += 1
        print(f"  f{fr}: " + "  ".join(hits))
print(f"=== frames with overlap: {total_hits} ===")
