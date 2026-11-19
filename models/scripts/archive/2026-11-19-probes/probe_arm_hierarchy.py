# -*- coding: utf-8 -*-
"""只读探测 v4：
1) 六轴机械手装配体 的层级树（判断哪些 EMPTY 可当关节）
2) CAD_silo / CAD_assembly / CAD_accessories / CAD_belt 的结构与关键部件
3) 工件候选（workpiece / 工件 / Part）位置
不调用 sys.exit。输出用缩进文本，紧凑。
"""
import bpy
import json
from mathutils import Vector

lines = []


def bbw(o):
    if o.type != "MESH" or not o.data:
        return None
    mw = o.matrix_world
    xs, ys, zs = [], [], []
    for v in o.data.vertices:
        p = mw @ v.co
        xs.append(p.x); ys.append(p.y); zs.append(p.z)
    return [round(min(xs), 3), round(max(xs), 3), round(min(ys), 3), round(max(ys), 3),
            round(min(zs), 3), round(max(zs), 3)]


def tree(o, depth=0, maxd=4):
    mn = sum(1 for d in o.children_recursive if d.type == "MESH")
    wl = o.matrix_world.translation
    lines.append("%s%s [%s] mesh=%d loc=(%.3f,%.3f,%.3f)" %
                 ("  " * depth, o.name, o.type, mn, wl.x, wl.y, wl.z))
    if depth < maxd:
        for c in sorted(o.children, key=lambda x: x.name):
            tree(c, depth + 1, maxd)


root = bpy.data.objects.get("六轴机械手装配体")
lines.append("===== 六轴机械手装配体 层级 =====")
if root:
    tree(root, 0, 3)

lines.append("")
lines.append("===== 各设备顶层空物体 =====")
for n in ["CAD_silo", "CAD_assembly", "CAD_accessories", "CAD_belt", "motor production line",
          "Continuous_Process", "Pump_Payload", "Fixture_Clamp", "Inspection_Probe",
          "Crane_Trolley", "Workpiece_CAD_Template", "Carrier_Master"]:
    o = bpy.data.objects.get(n)
    if not o:
        lines.append(n + " -> MISSING")
        continue
    lines.append("%s [%s] loc=(%.3f,%.3f,%.3f) children=%d mesh=%d" % (
        n, o.type, o.matrix_world.translation.x, o.matrix_world.translation.y,
        o.matrix_world.translation.z, len(o.children),
        sum(1 for d in o.children_recursive if d.type == "MESH")))
    for c in sorted(o.children, key=lambda x: x.name)[:25]:
        b = bbw(c) if c.type == "MESH" else None
        lines.append("     - %s [%s] children=%d %s" % (c.name, c.type, len(c.children), b if b else ""))

# 工件候选
lines.append("")
lines.append("===== 名字含 workpiece / 工件 / Part 的顶层与独立网格（前 30）=====")
n = 0
for o in bpy.data.objects:
    ln = o.name.lower()
    if ("workpiece" in ln or "工件" in o.name) and o.type in {"MESH", "EMPTY"}:
        lines.append("  %s [%s] %s" % (o.name, o.type, bbw(o)))
        n += 1
        if n >= 30:
            break

print("\n".join(lines))
