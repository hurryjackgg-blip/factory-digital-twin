# -*- coding: utf-8 -*-
"""只读探测 2：柱子相关的每一类对象的实尺寸、材质、父级；以及梁的断面。"""
import bpy, json
from mathutils import Vector

OUT = r"C:\Users\GoodLuck\AppData\Local\Temp\hall_cols2.json"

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

def rec(o):
    bb = wbbox(o)
    return {
        "name": o.name, "type": o.type,
        "parent": o.parent.name if o.parent else None,
        "verts": len(o.data.vertices) if o.type == 'MESH' and o.data else 0,
        "faces": len(o.data.polygons) if o.type == 'MESH' and o.data else 0,
        "dim": [round(v, 4) for v in o.dimensions],
        "bbox": bb,
        "loc": [round(v, 4) for v in o.location],
        "scale": [round(v, 4) for v in o.scale],
        "mats": [m.name for m in o.data.materials if m] if o.type == 'MESH' and o.data else [],
        "mods": [m.type for m in o.modifiers],
        "props": {k: str(o[k]) for k in o.keys() if not k.startswith('_')},
        "in_colls": [c.name for c in o.users_collection],
    }

col = [c for c in bpy.data.collections if '柱网' in c.name][0]
by = {}
for o in sorted(col.objects, key=lambda x: x.name):
    key = o.name.rsplit('.', 1)[0] if o.name.rsplit('.', 1)[-1].isdigit() else o.name
    by.setdefault(key, []).append(rec(o))

data = {"groups": {k: {"count": len(v), "samples": v[:4]} for k, v in by.items()}}

# 材质清单（含节点类型，判断能不能靠纯色/程序纹理提高观感）
mats = []
for m in bpy.data.materials:
    if not m.users:
        continue
    info = {"name": m.name, "users": m.users, "nodes": [], "use_nodes": m.use_nodes}
    if m.use_nodes and m.node_tree:
        for n in m.node_tree.nodes:
            info["nodes"].append(n.type)
    mats.append(info)
data["materials"] = mats

# 场景相机与渲染设置
sc = bpy.context.scene
data["scene"] = {"camera": sc.camera.name if sc.camera else None,
                 "engine": sc.render.engine, "res": [sc.render.resolution_x, sc.render.resolution_y],
                 "frame": sc.frame_current, "filepath": sc.render.filepath}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
print("OK groups=%d mats=%d -> %s" % (len(by), len(mats), OUT))
