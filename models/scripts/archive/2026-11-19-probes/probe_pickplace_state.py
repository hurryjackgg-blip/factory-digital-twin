# -*- coding: utf-8 -*-
"""只读探测：取放工况现场状态（2026-11-19 续做）。

1) 机械臂关节链是否存在、世界位置/轴/可达半径
2) 上料机（料仓 CAD_silo）近臂侧的取件面
3) 加工部分传送带（CAD_assembly 进料滚道）顶面高度与取放点
4) 工件候选与尺寸
5) 是否已有演示工件（DEMO_/Workpiece）
不调用 sys.exit，不写文件。
"""
import bpy
import json
from mathutils import Vector

out = {}
VL = bpy.context.view_layer
VL.update()


def wbb(o, only_mesh_children=True):
    xs, ys, zs = [], [], []
    objs = o.children_recursive if only_mesh_children else [o]
    for d in objs:
        if d.type != "MESH" or not d.data:
            continue
        mw = d.matrix_world
        for v in d.data.vertices:
            p = mw @ v.co
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
    if not xs:
        return None
    return [round(min(xs), 3), round(max(xs), 3), round(min(ys), 3), round(max(ys), 3),
            round(min(zs), 3), round(max(zs), 3)]


# ---------- 1 机械臂 ----------
arm = {}
root = bpy.data.objects.get("六轴机械手装配体")
arm["root_exists"] = root is not None
if root:
    arm["root_loc"] = [round(v, 4) for v in root.matrix_world.translation]
    arm["root_scale"] = [round(v, 4) for v in root.matrix_world.to_scale()]
    arm["children"] = [c.name for c in root.children]
for n in ["CHX3_J1_AZIMUTH", "CHX3_J2_BOOM", "CHX3_J3_FOREARM", "CHX3_J6_WRIST"]:
    o = bpy.data.objects.get(n)
    if not o:
        arm[n] = "MISSING"
        continue
    arm[n] = {"world": [round(v, 4) for v in o.matrix_world.translation],
              "axis": (list(o["joint_axis"]) if "joint_axis" in o else None),
              "children": [c.name for c in o.children],
              "rot_mode": o.rotation_mode}
out["arm"] = arm

# 夹持点（GRIPPER 组 bbox 中心）
WR = bpy.data.objects.get("CHX3_J6_WRIST")
if WR:
    gp = []
    for d in WR.children_recursive:
        if d.type == "MESH" and d.data and d.name.startswith("CHK-3"):
            mw = d.matrix_world
            for v in d.data.vertices:
                gp.append(mw @ v.co)
    if gp:
        xs = [p.x for p in gp]; ys = [p.y for p in gp]; zs = [p.z for p in gp]
        out["gripper_bbox"] = [round(min(xs), 3), round(max(xs), 3), round(min(ys), 3),
                               round(max(ys), 3), round(min(zs), 3), round(max(zs), 3)]
        out["gripper_center"] = [round((min(xs) + max(xs)) / 2, 3),
                                 round((min(ys) + max(ys)) / 2, 3),
                                 round((min(zs) + max(zs)) / 2, 3)]

# ---------- 2 上料机 / 料仓 ----------
silo = bpy.data.objects.get("CAD_silo")
s = {}
if silo:
    s["bbox"] = wbb(silo)
    kids = []
    for c in silo.children:
        kids.append({"n": c.name, "t": c.type, "bb": wbb(c) if c.type != "MESH" else wbb(c, False)})
    s["children"] = kids
    # 载盘工位
    mcs = []
    for o in bpy.data.objects:
        if o.name.startswith("Magazine_Carrier"):
            bb = wbb(o)
            if bb:
                mcs.append({"n": o.name, "bb": bb})
    mcs.sort(key=lambda d: d["bb"][0])
    s["carriers"] = mcs
out["silo"] = s

# 上料机独立空物体
for n in ["上料机", "CAD_feeder", "Feeder", "CAD_belt", "CAD_accessories"]:
    o = bpy.data.objects.get(n)
    if o:
        out.setdefault("other_units", {})[n] = {"t": o.type, "bb": wbb(o), "loc":
                                                [round(v, 3) for v in o.matrix_world.translation]}

# ---------- 3 加工部分传送带 ----------
asm = bpy.data.objects.get("CAD_assembly")
a = {}
if asm:
    a["loc"] = [round(v, 3) for v in asm.matrix_world.translation]
    a["bbox"] = wbb(asm)
    # 靠近机械臂（x > -10.2）的部件，按 x 排序，看接料滚道
    near = []
    for c in asm.children:
        bb = wbb(c) if c.type != "MESH" else wbb(c, False)
        if not bb:
            continue
        near.append({"n": c.name, "bb": bb})
    near.sort(key=lambda d: d["bb"][0])
    a["parts_sorted_by_x"] = near[:14]
    a["parts_xmax_tail"] = near[-6:]
    # 顶面（z 最大）且在 x< -8 的部件
    a["arm_side_top"] = [d for d in near if d["bb"][0] < -8.6 and d["bb"][5] > 0.7][:20]
out["assembly"] = a

# ---------- 4/5 工件候选 ----------
wp = []
for o in bpy.data.objects:
    ln = o.name.lower()
    if o.type != "MESH" or not o.data:
        continue
    if "workpiece" in ln or "工件" in o.name or o.name.startswith("DEMO_"):
        bb = wbb(o, False)
        wp.append({"n": o.name, "bb": bb})
out["workpiece_candidates"] = wp[:20]

out["demo_like"] = [o.name for o in bpy.data.objects if o.name.startswith("DEMO") or "PICKPLACE" in o.name.upper()]

# 场景统计
out["scene"] = {"objects": len(bpy.data.objects), "meshes": len(bpy.data.meshes),
                "collections": len(bpy.data.collections)}
out["file"] = bpy.data.filepath

print(json.dumps(out, ensure_ascii=False, indent=1))
