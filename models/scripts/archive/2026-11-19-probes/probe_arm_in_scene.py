# -*- coding: utf-8 -*-
"""只读探测：活场景里的 CHX-3 六轴机械臂 / CHK-3 夹爪 / 立式加工机床。
确认：1) 集合归属 2) 父级链（是否已拆关节）3) 世界 bbox 4) 是否有驱动空物体
不调用 sys.exit。
"""
import bpy
import json
from mathutils import Vector

rep = {}
PAT = ["CHX-3", "CHK-3", "chr", "机床", "加工中心", "立式", "CNC", "cnc"]

hits = {}
for o in bpy.data.objects:
    for p in PAT:
        if p in o.name:
            hits.setdefault(p, []).append(o)
rep["pat_counts"] = {k: len(v) for k, v in hits.items()}

# 以 CHX-3 / CHK-3 为主体
core = set()
for p in ["CHX-3", "CHK-3"]:
    for o in hits.get(p, []):
        core.add(o.name)

# 这些对象的父级（父不在 core 内 → 是根）
roots = {}
for n in core:
    o = bpy.data.objects[n]
    par = o.parent.name if o.parent else None
    if par is None or par not in core:
        roots.setdefault(par, []).append(n)
rep["outer_parents"] = {str(k): {"n": len(v), "sample": sorted(v)[:10]} for k, v in roots.items()}

# 集合归属
colmap = {}
for c in bpy.data.collections:
    got = [o.name for o in c.all_objects if o.name in core]
    if got:
        colmap[c.name] = len(got)
rep["collections_of_core"] = colmap

# 顶层父级空物体的世界变换 + 子树 bbox
def vbb(objs):
    xs, ys, zs = [], [], []
    for o in objs:
        if o.type != "MESH" or not o.data:
            continue
        mw = o.matrix_world
        for v in o.data.vertices:
            p = mw @ v.co
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
    if not xs:
        return None
    return [round(min(xs), 3), round(max(xs), 3), round(min(ys), 3), round(max(ys), 3),
            round(min(zs), 3), round(max(zs), 3)]

outer = {}
for par_name in roots:
    if par_name is None:
        continue
    po = bpy.data.objects.get(par_name)
    if not po:
        continue
    outer[par_name] = {
        "type": po.type,
        "world_loc": [round(v, 4) for v in po.matrix_world.translation],
        "bbox": vbb(list(po.children_recursive)),
        "mesh_n": sum(1 for d in po.children_recursive if d.type == "MESH"),
        "custom": {k: str(po[k]) for k in po.keys() if k != "_RNA_UI"},
        "parent": po.parent.name if po.parent else None,
    }
rep["outer_roots"] = outer

# 找可能的上料/料仓/输送带/加工段候选：所有 MESH 对象数 >0 的顶层空物体，带名字
cand = []
for o in bpy.data.objects:
    if o.type == "EMPTY" and o.parent is None:
        mn = sum(1 for d in o.children_recursive if d.type == "MESH")
        if mn >= 3:
            cand.append({"n": o.name, "mesh_n": mn, "bb": vbb(list(o.children_recursive)),
                         "loc": [round(v, 3) for v in o.matrix_world.translation]})
rep["top_empty_with_mesh"] = sorted(cand, key=lambda d: -d["mesh_n"])[:40]

print(json.dumps(rep, ensure_ascii=False))
