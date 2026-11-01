# -*- coding: utf-8 -*-
"""LINE_001 全线只读自检（活场景版）。

与 check_packaging.py 的区别：
- 覆盖 LINE_001 全部 11 个设备根节点（基础 6 台 + 包装段 5 台）；
- 悬空判定允许**跨设备支撑**（压印机下模坐在输送机上是合法的）；
- 跨设备三角面相交按资产两两比对，逐条列出，不做任何修改。

用法：
    python models\\scripts\\blender_bridge.py codefile models\\scripts\\check_line001.py

只读：不删除、不新建、不保存任何对象。
"""
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

bpy.context.view_layer.update()
print(f"=== check @ frame {bpy.context.scene.frame_current} "
      f"(static check: use frame 1) ===")

CODES = [
    "CONVEYOR_001", "MOTOR_001", "FEEDER_001", "PRESS_001",
    "VISION_001", "PLC_001",
    "OUTFEED_001", "CHECKWEIGH_001", "PACKER_001", "SEALER_001", "TABLE_001",
]
EPS = 0.002       # z 容差
TOL = 0.001       # 水平投影必须 >1mm


def islands(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    # 基础资产部分盒子是逐面拆顶点的（belt 24 顶点 = 6 个面各自独立），
    # 不焊接的话每个面都会被当成零厚度连通块而误报悬空。
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bm.verts.ensure_lookup_table()
    seen = set()
    out = []
    mw = obj.matrix_world
    for v in bm.verts:
        if v.index in seen:
            continue
        stack = [v]
        seen.add(v.index)
        cos = []
        while stack:
            c = stack.pop()
            cos.append(mw @ c.co)
            for e in c.link_edges:
                o = e.other_vert(c)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
        lo = Vector((min(p.x for p in cos), min(p.y for p in cos), min(p.z for p in cos)))
        hi = Vector((max(p.x for p in cos), max(p.y for p in cos), max(p.z for p in cos)))
        out.append((lo, hi, obj.name))
    bm.free()
    return out


def touches(a, b):
    return (min(a[1].x, b[1].x) - max(a[0].x, b[0].x) > TOL and
            min(a[1].y, b[1].y) - max(a[0].y, b[0].y) > TOL and
            min(a[1].z, b[1].z) - max(a[0].z, b[0].z) > -EPS)


# ---- 悬空：所有资产放在一起做跨设备可达性传播 ----
blocks = []
owner = []
per_asset = {}
for code in CODES:
    root = bpy.data.objects.get(code)
    if root is None:
        print("MISSING", code)
        continue
    n = 0
    for o in root.children_recursive:
        if o.type != "MESH" or "deviceCode" not in o.keys():
            continue  # 跳过被搬运的产品（carry_/product_ 等，无 deviceCode）
        for b in islands(o):
            blocks.append(b)
            owner.append(code)
            n += 1
    per_asset[code] = n

supported = set(i for i, b in enumerate(blocks) if b[0].z <= EPS)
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

print("=== LINE_001 floating ===")
total = 0
for code in CODES:
    idx = [i for i, c in enumerate(owner) if c == code]
    fl = [i for i in idx if i not in supported]
    total += len(fl)
    print(f"{code}: islands={per_asset.get(code, 0)} floating={len(fl)}")
    for i in sorted(fl, key=lambda k: -blocks[k][0].z)[:8]:
        lo, hi, nm = blocks[i]
        print(f"  FLOAT z {lo.z:.3f}~{hi.z:.3f} x {lo.x:.3f}~{hi.x:.3f} "
              f"y {lo.y:.3f}~{hi.y:.3f} {nm}")
print(f"total floating={total}")

# ---- 跨设备三角面相交 ----
def bvh(o):
    mw = o.matrix_world
    return BVHTree.FromPolygons([mw @ v.co for v in o.data.vertices],
                                [tuple(p.vertices) for p in o.data.polygons],
                                all_triangles=False)


def bb(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
            Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))))


roots = {}
for code in CODES:
    r = bpy.data.objects.get(code)
    if r:
        roots[code] = set(r.children_recursive) | {r}

hits = []
cache = {}
for ai, ca in enumerate(CODES):
    if ca not in roots:
        continue
    for cb in CODES[ai + 1:]:
        if cb not in roots:
            continue
        for oa in [o for o in roots[ca] if o.type == "MESH"]:
            ba = bb(oa)
            for ob in [o for o in roots[cb] if o.type == "MESH"]:
                bo = bb(ob)
                if (min(ba[1].x, bo[1].x) - max(ba[0].x, bo[0].x) <= 0.0005 or
                        min(ba[1].y, bo[1].y) - max(ba[0].y, bo[0].y) <= 0.0005 or
                        min(ba[1].z, bo[1].z) - max(ba[0].z, bo[0].z) <= 0.0005):
                    continue
                try:
                    if oa.name not in cache:
                        cache[oa.name] = bvh(oa)
                    if ob.name not in cache:
                        cache[ob.name] = bvh(ob)
                    ov = cache[oa.name].overlap(cache[ob.name])
                except Exception:
                    continue
                if ov:
                    hits.append((ca, cb, oa.name, ob.name, len(ov)))

print(f"=== cross-asset triangle intersections: {len(hits)} ===")
for ca, cb, na, nb, n in sorted(hits, key=lambda h: -h[4])[:60]:
    print(f"  {ca} <-> {cb}: {na} / {nb} tris={n}")
