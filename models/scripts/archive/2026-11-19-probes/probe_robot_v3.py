# -*- coding: utf-8 -*-
"""只读探测 v3：
1) 关节空物体的世界变换（判断旋转轴朝向）
2) 每个关节下挂了哪些网格（父子树）
3) 整厂设备集合的世界 bbox（用顶点重算，避免 bound_box 缓存）
4) Product 托盘/工件空物体清单
不调用 sys.exit。
"""
import bpy
import json
from mathutils import Vector

rep = {}


def vbb(objs, limit=None):
    xs, ys, zs = [], [], []
    n = 0
    for o in objs:
        if o.type != "MESH" or not o.data:
            continue
        mw = o.matrix_world
        for v in o.data.vertices:
            p = mw @ v.co
            xs.append(p.x)
            ys.append(p.y)
            zs.append(p.z)
        n += 1
        if limit and n >= limit:
            break
    if not xs:
        return None
    return [round(min(xs), 3), round(max(xs), 3), round(min(ys), 3), round(max(ys), 3),
            round(min(zs), 3), round(max(zs), 3)]


def desc_names(o):
    out = []
    for c in o.children:
        out.append({"n": c.name, "t": c.type})
    return out


# ---------- 1/2 关节 ----------
JOINTS = ["TP80_J1", "TP80_J2", "TP80_R", "TP80_Z",
          "UR_J1", "UR_J2", "UR_J3", "UR_J4", "UR_J5", "UR_J6"]
jt = {}
for n in JOINTS:
    o = bpy.data.objects.get(n)
    if not o:
        jt[n] = "MISSING"
        continue
    mw = o.matrix_world
    m2 = o.matrix_world.copy()
    m2.translation = Vector((0, 0, 0))
    jt[n] = {
        "world_loc": [round(v, 4) for v in mw.translation],
        "parent": o.parent.name if o.parent else None,
        "rot_mode": o.rotation_mode,
        "rot_euler_deg": [round(a * 57.29578, 2) for a in mw.to_euler()],
        # 局部坐标轴在世界中的方向
        "axis_X": [round(v, 3) for v in m2.col[0].to_3d().normalized()],
        "axis_Y": [round(v, 3) for v in m2.col[1].to_3d().normalized()],
        "axis_Z": [round(v, 3) for v in m2.col[2].to_3d().normalized()],
        "children_n": len(o.children),
        "children": desc_names(o)[:12],
        "mesh_desc": sum(1 for d in o.children_recursive if d.type == "MESH"),
        "bbbox_world": vbb(list(o.children_recursive)),
        "custom": {k: o[k] for k in o.keys() if k != "_RNA_UI"},
    }
rep["joints"] = jt

# ---------- 3 设备集合 bbox ----------
ROOT = bpy.data.collections.get("CAD | \u771f\u5b9e\u8bbe\u5907 \u00b7 \u6309\u88c5\u914d\u6574\u7406")
eq = {}
if ROOT:
    for c in ROOT.children:
        eq[c.name] = {"n": len(c.all_objects), "bbox": vbb(list(c.all_objects))}
rep["equipment_sets"] = eq

HALL = ["09 \u00b7 \u60ac\u81c2\u540a\u4e0e\u63d0\u5347\u88c5\u7f6e", "06 \u00b7 \u4e0a\u6e38\u8bbe\u5907",
        "01 \u00b7 \u8f93\u9001\u4e0e\u652f\u6491\u7cfb\u7edf", "02 \u00b7 TP80 \u9ad8\u901f\u673a\u5668\u4eba",
        "03 \u00b7 UR \u534f\u4f5c\u673a\u5668\u4eba", "04 \u00b7 \u53cc\u6cf5\u589e\u538b\u673a\u7ec4",
        "05 \u00b7 \u53cc\u7acb\u5f0f\u5faa\u73af\u6cf5", "07 \u00b7 \u5367\u5f0f\u6cf5\u6d4b\u8bd5\u53f0",
        "08 \u00b7 \u672b\u7aef\u7535\u673a\u5de5\u4f4d", "10 \u00b7 \u5b9a\u4f4d\u5939\u6301\u673a\u6784",
        "11 \u00b7 \u5939\u5177\u9a71\u52a8\u51cf\u901f\u673a", "Continuous | \u8fde\u7eed\u5de5\u5355\u4e0e\u6841\u67b6\u4ea4\u63a5 \u00b7 \u9879\u76ee\u9002\u914d"]
hs = {}
for n in HALL:
    c = bpy.data.collections.get(n)
    if c:
        hs[n] = {"n": len(c.all_objects), "bbox": vbb(list(c.all_objects))}
rep["hall_sets"] = hs

# ---------- 4 Product ----------
P = bpy.data.collections.get("Product | CAD \u7535\u673a\u5de5\u4ef6\u4e0e\u6258\u76d8")
pl = []
if P:
    for o in sorted(P.all_objects, key=lambda x: x.name):
        if o.type == "EMPTY" and o.parent is None:
            pl.append({"n": o.name, "bb": vbb(list(o.children_recursive)), "mesh_n": sum(1 for d in o.children_recursive if d.type == "MESH")})
rep["product_roots"] = pl
rep["product_bbox"] = vbb(list(P.all_objects)) if P else None

# ---------- Magazine ----------
mc = []
for o in bpy.data.objects:
    if o.name.startswith("Magazine_Carrier"):
        mc.append({"n": o.name, "loc": [round(v, 3) for v in o.matrix_world.translation],
                   "mesh_n": sum(1 for d in o.children_recursive if d.type == "MESH")})
rep["magazine_carriers"] = mc

print(json.dumps(rep, ensure_ascii=False))
