# -*- coding: utf-8 -*-
"""只读探测 6：CHX-3 手腕内部几何，判断能不能再拆出 J5(俯仰)/J6(回转)。

输出腕部相关零件的世界 bbox 中心与包围尺寸，并给出：
 - 前臂方向（肘 O3 -> 夹持点 E）
 - 沿前臂方向的 t 值（投影），便于看哪些零件在法兰近端/远端
只读。
"""
import bpy
import json
from mathutils import Vector

out = {}
WR = bpy.data.objects.get("CHX3_J6_WRIST")
J3 = bpy.data.objects.get("CHX3_J3_FOREARM")
if not (WR and J3):
    out["error"] = "missing"
else:
    O3 = J3.matrix_world.translation.copy()

    def info(o):
        mw = o.matrix_world
        xs = []; ys = []; zs = []
        for v in o.data.vertices:
            p = mw @ v.co
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
        if not xs:
            return None
        c = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))
        return c, (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))

    # 夹持点
    xs = []; ys = []; zs = []
    for d in WR.children_recursive:
        if d.type == "MESH" and d.data and d.name.startswith("CHK-3"):
            mw = d.matrix_world
            for v in d.data.vertices:
                p = mw @ v.co
                xs.append(p.x); ys.append(p.y); zs.append(p.z)
    E = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))
    fdir = (E - O3).normalized()
    out["forearm"] = {"O3": [round(v, 3) for v in O3], "E": [round(v, 3) for v in E],
                      "dir": [round(v, 4) for v in fdir],
                      "len": round((E - O3).length, 4)}

    rows = []
    for o in WR.children_recursive:
        if o.type != "MESH" or not o.data:
            continue
        r = info(o)
        if not r:
            continue
        c, size = r
        rows.append({"n": o.name, "c": [round(v, 3) for v in c],
                     "size": [round(v, 3) for v in size],
                     "t": round((c - O3).dot(fdir), 3),
                     "radial": round(((c - O3) - fdir * (c - O3).dot(fdir)).length, 3)})
    rows.sort(key=lambda d: d["t"])
    out["parts"] = rows

print(json.dumps(out, ensure_ascii=False, indent=1))
