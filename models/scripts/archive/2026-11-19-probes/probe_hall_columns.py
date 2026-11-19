# -*- coding: utf-8 -*-
"""只读探测：把 Hall 柱网/梁板 的结构导出到 JSON 文件，控制台只回一行摘要。
避开桥的返回长度限制。不改场景。"""
import bpy, json
from mathutils import Vector

OUT = r"C:\Users\GoodLuck\AppData\Local\Temp\hall_cols.json"

def wbbox(o):
    if o.type != 'MESH' or o.data is None or len(o.data.vertices) == 0:
        return None
    mw = o.matrix_world
    mn = [1e18]*3; mx = [-1e18]*3
    for c in o.bound_box:
        w = mw @ Vector(c)
        for i in range(3):
            if w[i] < mn[i]: mn[i] = w[i]
            if w[i] > mx[i]: mx[i] = w[i]
    return ([round(v, 4) for v in mn], [round(v, 4) for v in mx])

data = {"collections": {}, "objects": []}
col = None
for c in bpy.data.collections:
    if '柱网' in c.name:
        col = c
data["target"] = col.name if col else None

for c in bpy.data.collections:
    if c.name.startswith('Hall'):
        data["collections"][c.name] = len(c.objects)

for o in sorted(col.objects, key=lambda x: x.name):
    bb = wbbox(o)
    rec = {
        "name": o.name,
        "type": o.type,
        "parent": o.parent.name if o.parent else None,
        "verts": len(o.data.vertices) if o.type == 'MESH' and o.data else 0,
        "faces": len(o.data.polygons) if o.type == 'MESH' and o.data else 0,
        "bbox": bb,
        "dims": [round(v, 4) for v in o.dimensions],
        "loc": [round(v, 4) for v in o.location],
        "rot_mode": o.rotation_mode,
        "rot_euler": [round(v, 4) for v in o.rotation_euler],
        "scale": [round(v, 4) for v in o.scale],
        "mats": [m.name for m in o.data.materials if m] if o.type == 'MESH' and o.data else [],
        "mods": [m.type for m in o.modifiers],
        "hide_viewport": o.hide_viewport,
        "hide_render": o.hide_render,
    }
    data["objects"].append(rec)

# 顺带看看场景里其它与厂房外壳相关的东西：梁、屋面
data["other"] = []
for o in bpy.data.objects:
    if any(k in o.name for k in ('梁', '屋面', '墙', '檩', '屋架', '板')):
        bb = wbbox(o)
        data["other"].append({"name": o.name, "type": o.type,
                              "verts": len(o.data.vertices) if o.type == 'MESH' and o.data else 0,
                              "bbox": bb,
                              "mats": [m.name for m in o.data.materials if m] if o.type == 'MESH' and o.data else []})

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)

print("OK target=%s objs=%d other=%d -> %s" % (data["target"], len(data["objects"]), len(data["other"]), OUT))
