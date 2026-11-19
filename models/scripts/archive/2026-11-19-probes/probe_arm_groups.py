# -*- coding: utf-8 -*-
"""只读探测 v6：CHX-3 部件按名称前缀分组，输出每组的世界 bbox 与质心，
用于判断能否可靠拆成 6 个关节。
不调用 sys.exit。
"""
import bpy
import json
from mathutils import Vector

RULES = [
    ("GRIPPER", ["CHK-3"]),
    ("BASE_FIX", ["箱体底座", "小电箱", "底盘法兰盖"]),
    ("J1_AZIMUTH", ["底盘旋转"]),
    ("J2_BOOM", ["大手臂", "连杆", "TVM-611", "驱动臂座"]),
    ("J3_FOREARM", ["小手臂"]),
    ("J6_WRIST", ["手腕", "腕部", "前爪"]),
]

groups = {}
unknown = []

for o in bpy.data.objects:
    if o.type != "EMPTY" or not (o.name.startswith("CHX-3") or o.name.startswith("CHK-3")):
        continue
    if o.parent is None or o.parent.name != "六轴机械手装配体":
        continue
    hit = None
    for g, keys in RULES:
        for k in keys:
            if k in o.name:
                hit = g
                break
        if hit:
            break
    if hit is None:
        unknown.append(o.name)
        continue
    xs, ys, zs = [], [], []
    for d in o.children_recursive:
        if d.type != "MESH" or not d.data:
            continue
        mw = d.matrix_world
        for v in d.data.vertices:
            p = mw @ v.co
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
    if not xs:
        continue
    g = groups.setdefault(hit, {"n_parts": 0, "n_mesh": 0, "bb": None, "names": []})
    g["n_parts"] += 1
    g["n_mesh"] += sum(1 for d in o.children_recursive if d.type == "MESH")
    g["names"].append(o.name)
    cur = g["bb"]
    nb = [min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)]
    g["bb"] = nb if cur is None else [min(cur[0], nb[0]), max(cur[1], nb[1]),
                                      min(cur[2], nb[2]), max(cur[3], nb[3]),
                                      min(cur[4], nb[4]), max(cur[5], nb[5])]

for k, g in groups.items():
    g["bb"] = [round(v, 3) for v in g["bb"]]
    g["names"] = sorted(g["names"])

print(json.dumps({"groups": groups, "unknown": sorted(unknown)}, ensure_ascii=False))
