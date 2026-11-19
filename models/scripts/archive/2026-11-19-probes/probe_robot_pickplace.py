# -*- coding: utf-8 -*-
"""只读探测：当前场景的 blend 路径、集合树、与机械臂/上料/传送带相关的对象。

不使用 raise SystemExit / sys.exit —— 桥里 exit 会直接杀掉 Blender。
"""
import bpy
import json
import re

out = {}
out["file"] = bpy.data.filepath or "<unsaved>"
out["is_dirty"] = bpy.data.is_dirty
out["unit_scale_length"] = bpy.context.scene.unit_settings.scale_length
out["object_count"] = len(bpy.data.objects)

# ---- 集合树（含每个集合的直接对象数 / 递归对象数）----
cols = []
for c in bpy.data.collections:
    rec = set()

    def walk(col):
        for o in col.objects:
            rec.add(o.name)
        for ch in col.children:
            walk(ch)

    walk(c)
    cols.append({"name": c.name, "direct": len(c.objects), "recursive": len(rec),
                 "children": [ch.name for ch in c.children]})
out["collections"] = sorted(cols, key=lambda d: -d["recursive"])

# ---- 关键字命中的对象 ----
KW = ["机械臂", "机器人", "robot", "Robot", "ROBOT", "臂", "上料", "料仓", "feeder",
      "gripper", "爪", "夹爪", "joint", "传送带", "belt", "Belt", "conveyor", "Conveyor",
      "加工", "CNC", "机床", "spindle", "工件"]
hits = {}
for o in bpy.data.objects:
    for k in KW:
        if k in o.name:
            hits.setdefault(k, []).append((o.name, o.type))
short = {}
for k, v in hits.items():
    short[k] = {"n": len(v), "sample": [x[0] for x in v[:12]]}
out["keyword_hits"] = short

# ---- 顶层根物体（无父级）+ 世界 bbox ----
def wbbox(o):
    try:
        pts = [o.matrix_world @ v.co for v in o.bound_box and []]  # placeholder
    except Exception:
        pass
    from mathutils import Vector
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [p.x for p in cs]
    ys = [p.y for p in cs]
    zs = [p.z for p in cs]
    return [round(min(xs), 3), round(max(xs), 3),
            round(min(ys), 3), round(max(ys), 3),
            round(min(zs), 3), round(max(zs), 3)]

roots = [o for o in bpy.data.objects if o.parent is None and o.type in {"EMPTY", "MESH"}]
rlist = []
for o in roots:
    try:
        bb = wbbox(o)
    except Exception:
        bb = None
    rlist.append({"name": o.name, "type": o.type,
                  "loc": [round(v, 3) for v in o.location],
                  "bbox": bb,
                  "deviceCode": o.get("deviceCode")})
out["root_objects"] = rlist[:80]
out["root_count"] = len(roots)

print(json.dumps(out, ensure_ascii=False, indent=1)[:20000])
