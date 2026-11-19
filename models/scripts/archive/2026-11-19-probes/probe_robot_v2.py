# -*- coding: utf-8 -*-
"""只读探测 v2：聚焦 `02·TP80` / `03·UR` / `09·悬臂吊` / `06·上游设备` / `01·输送` / `Motion*` / `Product*`。
输出紧凑，避免刷屏。不使用 sys.exit。
"""
import bpy
import json
from mathutils import Vector

TARGETS = [
    "Motion | \u8054\u52a8\u63a7\u5236\u4e0e\u5de5\u5e8f",
    "Motion | TP80 \u00b7 CAD \u8f74\u5fc3",
    "02 \u00b7 TP80 \u9ad8\u901f\u673a\u5668\u4eba",
    "03 \u00b7 UR \u534f\u4f5c\u673a\u5668\u4eba",
    "09 \u00b7 \u60ac\u81c2\u540a\u4e0e\u63d0\u5347\u88c5\u7f6e",
    "06 \u00b7 \u4e0a\u6e38\u8bbe\u5907",
    "01 \u00b7 \u8f93\u9001\u4e0e\u652f\u6491\u7cfb\u7edf",
    "Product | CAD \u7535\u673a\u5de5\u4ef6\u4e0e\u6258\u76d8",
    "Hall | CAD\u8bbe\u5907\u673a\u6784\u52a8\u4f5c",
    "CAD | belt",
]


def bb(o):
    try:
        cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    except Exception:
        return None
    return [round(min(p.x for p in cs), 2), round(max(p.x for p in cs), 2),
            round(min(p.y for p in cs), 2), round(max(p.y for p in cs), 2),
            round(min(p.z for p in cs), 2), round(max(p.z for p in cs), 2)]


def col_bbox(c):
    xs, ys, zs = [], [], []
    got = 0
    for o in c.all_objects:
        if o.type != "MESH":
            continue
        b = bb(o)
        if not b:
            continue
        xs += [b[0], b[1]]
        ys += [b[2], b[3]]
        zs += [b[4], b[5]]
        got += 1
    if not got:
        return None
    return [round(min(xs), 2), round(max(xs), 2), round(min(ys), 2), round(max(ys), 2),
            round(min(zs), 2), round(max(zs), 2)]


rep = {}
for name in TARGETS:
    c = bpy.data.collections.get(name)
    if not c:
        rep[name] = "MISSING"
        continue
    objs = sorted(c.all_objects, key=lambda o: o.name)
    rep[name] = {"count": len(objs), "bbox": col_bbox(c),
                 "objects": [{"n": o.name, "t": o.type} for o in objs[:40]]}

# 所有 action / 驱动
rep["actions"] = [{"name": a.name, "frame_range": list(a.frame_range)} for a in bpy.data.actions][:30]
rep["drivers"] = []
for o in bpy.data.objects:
    ad = getattr(o, "animation_data", None)
    if ad and ad.drivers:
        rep["drivers"].append({"obj": o.name,
                               "targets": [d.data_path for d in ad.drivers]})
rep["drivers"] = rep["drivers"][:40]

# 带 deviceCode 的对象
dc = {}
for o in bpy.data.objects:
    v = o.get("deviceCode")
    if v:
        dc.setdefault(str(v), []).append(o.name)
rep["deviceCodes"] = {k: {"n": len(v), "sample": v[:5]} for k, v in dc.items()}

# 关键帧时刻
rep["scene"] = {"frame_current": bpy.context.scene.frame_current,
                "frame_start": bpy.context.scene.frame_start,
                "frame_end": bpy.context.scene.frame_end,
                "fps": bpy.context.scene.render.fps}

print(json.dumps(rep, ensure_ascii=False, indent=0))
