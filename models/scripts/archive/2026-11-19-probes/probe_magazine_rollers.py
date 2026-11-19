# -*- coding: utf-8 -*-
"""只读探测 v7：
1) Magazine_Carrier_0/15 的子件名与 bbox（判断料仓里的"工件"是什么）
2) CAD_assembly 里滚筒特征（各部件 x/y/z 范围内、形状扁圆的件）
3) 夹爪两片的实际对象与位置（用于开合动画）
不调用 sys.exit。
"""
import bpy
import json
from mathutils import Vector

out = {}

# --- 1 料仓托架内部 ---
for cn in ["Magazine_Carrier_0", "Magazine_Carrier_15"]:
    o = bpy.data.objects.get(cn)
    if not o:
        out[cn] = "MISSING"
        continue
    parts = []
    for d in o.children_recursive:
        if d.type != "MESH" or not d.data:
            continue
        mw = d.matrix_world
        xs, ys, zs = [], [], []
        for v in d.data.vertices:
            p = mw @ v.co
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
        parts.append({"n": d.name,
                      "bb": [round(min(xs), 3), round(max(xs), 3), round(min(ys), 3),
                             round(max(ys), 3), round(min(zs), 3), round(max(zs), 3)]})
    out[cn] = {"mesh_n": len(parts), "parts": parts}

# --- 2 CAD_assembly 滚筒：找"轴向水平、长度相近、半径相近"的圆柱 ---
asm = bpy.data.objects.get("CAD_assembly")
rollers = []
if asm:
    for c in asm.children:
        if c.type != "MESH" or not c.data:
            continue
        mw = c.matrix_world
        xs, ys, zs = [], [], []
        for v in c.data.vertices:
            p = mw @ v.co
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
        if not xs:
            continue
        dx = max(xs) - min(xs); dy = max(ys) - min(ys); dz = max(zs) - min(zs)
        # 圆柱横放：某一水平向很长，另两向接近且较小
        if min(dx, dy, dz) > 0.001:
            if (dy > 0.35 and dy < 1.2 and dx < 0.12 and dz < 0.12 and abs(dx - dz) < 0.03) or \
               (dx > 0.35 and dx < 1.2 and dy < 0.12 and dz < 0.12 and abs(dy - dz) < 0.03):
                rollers.append({"n": c.name,
                                "bb": [round(min(xs), 3), round(max(xs), 3), round(min(ys), 3),
                                       round(max(ys), 3), round(min(zs), 3), round(max(zs), 3)],
                                "d": [round(dx, 3), round(dy, 3), round(dz, 3)]})
out["rollers"] = sorted(rollers, key=lambda r: r["bb"][0])[:40]
out["roller_count"] = len(rollers)

# --- 3 夹爪两片 ---
grip = []
for o in bpy.data.objects:
    if o.type != "MESH" or "CHK-3" not in o.name:
        continue
    mw = o.matrix_world
    xs, ys, zs = [], [], []
    for v in o.data.vertices:
        p = mw @ v.co
        xs.append(p.x); ys.append(p.y); zs.append(p.z)
    grip.append({"n": o.name,
                 "bb": [round(min(xs), 3), round(max(xs), 3), round(min(ys), 3),
                        round(max(ys), 3), round(min(zs), 3), round(max(zs), 3)]})
out["gripper"] = grip

print(json.dumps(out, ensure_ascii=False))
