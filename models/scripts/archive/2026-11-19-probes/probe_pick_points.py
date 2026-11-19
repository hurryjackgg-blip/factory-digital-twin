# -*- coding: utf-8 -*-
"""只读探测 v5：标定取放点位。
1) 料仓 16 工位（Magazine_Carrier_*）各自的 bbox 与中心
2) CAD_assembly 在机器人附近（y 0.3..1.8）的部件分布，找"传送带/滚筒"特征
3) 六轴机械臂的关节近似中心与连杆长度
不调用 sys.exit。
"""
import bpy
import json
from mathutils import Vector

out = {}

# ---------- 1 料仓工位 ----------
mcs = []
for o in bpy.data.objects:
    if o.name.startswith("Magazine_Carrier"):
        xs, ys, zs = [], [], []
        for d in o.children_recursive:
            if d.type != "MESH" or not d.data:
                continue
            mw = d.matrix_world
            for v in d.data.vertices:
                p = mw @ v.co
                xs.append(p.x); ys.append(p.y); zs.append(p.z)
        if xs:
            mcs.append({"n": o.name,
                        "bb": [round(min(xs), 3), round(max(xs), 3),
                               round(min(ys), 3), round(max(ys), 3),
                               round(min(zs), 3), round(max(zs), 3)]})
mcs.sort(key=lambda d: (round(d["bb"][2], 2), d["bb"][0]))
out["magazine"] = mcs

# ---------- 2 CAD_assembly 按 y 分带 ----------
asm = bpy.data.objects.get("CAD_assembly")
bands = {}
if asm:
    for c in asm.children:
        if c.type != "MESH" or not c.data:
            continue
        mw = c.matrix_world
        ys = [(mw @ v.co).y for v in c.data.vertices]
        zs = [(mw @ v.co).z for v in c.data.vertices]
        if not ys:
            continue
        ymid = (min(ys) + max(ys)) / 2.0
        zmid = (min(zs) + max(zs)) / 2.0
        key = "y%+.1f" % (round(ymid * 2) / 2.0)
        b = bands.setdefault(key, {"n": 0, "zmin": 9, "zmax": -9})
        b["n"] += 1
        b["zmin"] = round(min(b["zmin"], min(zs)), 2)
        b["zmax"] = round(max(b["zmax"], max(zs)), 2)
out["assembly_y_bands"] = {k: bands[k] for k in sorted(bands)}

# 名字像传送带/滚筒的部件（全场景）
kw = ["belt", "Belt", "roller", "Roller", "conveyor", "Conveyor", "\u6eda\u7b52", "\u4f20\u9001", "\u76ae\u5e26"]
names = {}
for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    for k in kw:
        if k in o.name:
            names.setdefault(k, []).append(o.name)
out["belt_like"] = {k: {"n": len(v), "sample": v[:8]} for k, v in names.items()}

# ---------- 3 机械臂关键点 ----------
def wl(n):
    o = bpy.data.objects.get(n)
    return [round(v, 4) for v in o.matrix_world.translation] if o else None


key = ["CHX-3\u5e95\u76d8\u65cb\u8f6c51315\u8f74\u627f-2",
       "CHX-3\u5e95\u76d8\u65cb\u8f6c\u6da1\u8f6e\u7bb1-1",
       "CHX-3\u9a71\u52a8\u81c2\u5ea7-1",
       "CHX-3\u5927\u624b\u81c22-1",
       "CHX-3\u5c0f\u624b\u81c2\u5ea7-2",
       "CHX-3\u5c0f\u624b\u81c2\u5173\u8282\u8f74\u82af-1",
       "CHX-3\u624b\u8155\u524d\u7aef\u65cb\u8f6c\u6cd5\u5170-1",
       "CHK-3\u524d\u722a\u56fa\u5b9a\u5ea7-2",
       "CHK-3\u524d\u722a\u6cd5\u5170-1"]
out["arm_key_points"] = {n: wl(n) for n in key}


def dist(a, b):
    if not a or not b:
        return None
    return round(((a[0]-b[0])**2 + (a[1]-b[1])**2 + (a[2]-b[2])**2) ** 0.5, 3)


base = wl("CHX-3\u5e95\u76d8\u65cb\u8f6c51315\u8f74\u627f-2")
elb = wl("CHX-3\u5c0f\u624b\u81c2\u5ea7-2")
wri = wl("CHK-3\u524d\u722a\u56fa\u5b9a\u5ea7-2")
out["link_len"] = {"base_to_elbow": dist(base, elb), "elbow_to_wrist": dist(elb, wri),
                   "reach_max": dist(base, wri), "base": base}

# 到料仓最近工位 / 到 assembly 近边的距离
if base and mcs:
    best = min(mcs, key=lambda d: dist(base, [d["bb"][0], d["bb"][2], d["bb"][4]]))
    out["nearest_magazine"] = best
    out["nearest_magazine_dist_from_base"] = dist(base, [best["bb"][0], best["bb"][2], best["bb"][4]])

print(json.dumps(out, ensure_ascii=False))
