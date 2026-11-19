# -*- coding: utf-8 -*-
"""只读规划 3：机械臂基座平移量搜索。

在“不动其他设备”的前提下，搜索臂基座平移 (dx, dy)，使：
  A) 取件点 = 料仓 15 号工位中心 (z 1.02) 可达，且前臂对料仓几何的净空 >= 0.10 m
  B) 放件点 = 加工段左端链板段顶面 (−10.16, 1.72, 1.05) 可达，余量 >= 0.12 m
输出各候选的目标函数值。只读；结束后恢复 root 变换与关节。
"""
import bpy
import json
import math
from mathutils import Vector, Quaternion, kdtree

ROOT = bpy.data.objects.get("六轴机械手装配体")
J1 = bpy.data.objects.get("CHX3_J1_AZIMUTH")
J2 = bpy.data.objects.get("CHX3_J2_BOOM")
J3 = bpy.data.objects.get("CHX3_J3_FOREARM")
WR = bpy.data.objects.get("CHX3_J6_WRIST")

ROOT0 = ROOT.matrix_world.copy()
VL = bpy.context.view_layer

PICK = Vector((-9.196, -2.174, 1.02))
PLACE = Vector((-10.16, 1.72, 1.05))

# 环境点云（料仓 + 加工段）
pts = []
for top_name in ("CAD_silo", "CAD_assembly"):
    top = bpy.data.objects.get(top_name)
    if not top:
        continue
    for o in top.children_recursive:
        if o.type != "MESH" or not o.data:
            continue
        mw = o.matrix_world
        for v in o.data.vertices:
            p = mw @ v.co
            if -11.4 <= p.x <= -8.0 and -3.4 <= p.y <= 2.6 and 0.0 <= p.z <= 2.6:
                pts.append((p.x, p.y, p.z))
kd = kdtree.KDTree(len(pts))
for i, p in enumerate(pts):
    kd.insert(p, i)
kd.balance()

A2 = Vector(tuple(J2["joint_axis"])).normalized()
A3 = Vector(tuple(J3["joint_axis"])).normalized()
base_O1 = J1.matrix_world.translation.copy()
base_O2 = J2.matrix_world.translation.copy()
base_O3 = J3.matrix_world.translation.copy()
xs = []; ys = []; zs = []
for d in WR.children_recursive:
    if d.type == "MESH" and d.data and d.name.startswith("CHK-3"):
        mw = d.matrix_world
        for v in d.data.vertices:
            p = mw @ v.co
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
base_E = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))
L1 = (base_O3 - base_O2).length
L2 = (base_E - base_O3).length
u0 = Vector((A2.y, -A2.x, 0.0)).normalized()
w0 = Vector((0, 0, 1))
base_az = math.atan2(u0.y, u0.x)
th1_0 = math.atan2((base_O3 - base_O2).dot(w0), (base_O3 - base_O2).dot(u0))
th2_0 = math.atan2((base_E - base_O3).dot(w0), (base_E - base_O3).dot(u0))


def ik(P, O1, O2, elbow_up=True):
    pv = Vector((P.x - O1.x, P.y - O1.y, 0.0))
    tgt_az = math.atan2(pv.y, pv.x)
    j1 = tgt_az - base_az
    o2rel = O2 - O1
    c, s = math.cos(j1), math.sin(j1)
    O2p = O1 + Vector((c * o2rel.x - s * o2rel.y, s * o2rel.x + c * o2rel.y, o2rel.z))
    u = Vector((math.cos(tgt_az), math.sin(tgt_az), 0.0))
    d = P - O2p
    du, dw = d.dot(u), d.dot(w0)
    Dd = math.hypot(du, dw)
    over = Dd - (L1 + L2 - 1e-4)
    if over > 0:
        Dd = L1 + L2 - 1e-4
    cos_e = max(-1.0, min(1.0, (L1 * L1 + L2 * L2 - Dd * Dd) / (2 * L1 * L2)))
    inner = math.acos(cos_e)
    cos_a = max(-1.0, min(1.0, (L1 * L1 + Dd * Dd - L2 * L2) / (2 * L1 * Dd)))
    alpha = math.acos(cos_a)
    aim = math.atan2(dw, du)
    th1 = aim + alpha if elbow_up else aim - alpha
    th2 = th1 - (math.pi - inner) if elbow_up else th1 + (math.pi - inner)
    return (j1, -(th1 - th1_0), (th2 - th1) - (th2_0 - th1_0)), over


def apply(j):
    J1.rotation_quaternion = Quaternion((0, 0, 1), j[0])
    J2.rotation_quaternion = Quaternion(A2, j[1])
    J3.rotation_quaternion = Quaternion(A3, j[2])
    VL.update()


def seg_clear(a, b, n=40):
    best = 1e9
    for i in range(n + 1):
        q = a + (b - a) * (i / float(n))
        co, idx, d = kd.find(q)
        if d < best:
            best = d
    return best


LOC_E = WR.matrix_world.inverted() @ base_E
tool_local = LOC_E.normalized()

rows = []
for dy in [0.0, 0.10, 0.20, 0.30, 0.40, 0.50]:
    for dx in [-0.10, 0.0, 0.10, 0.20, 0.30]:
        off = Vector((dx, dy, 0.0))
        ROOT.matrix_world = ROOT0.copy()
        ROOT.location = ROOT0.translation + off
        VL.update()
        O1 = J1.matrix_world.translation.copy()
        O2 = J2.matrix_world.translation.copy()

        pick_m = (PICK - O2).length
        place_m = (PLACE - O2).length
        sol, over = ik(PICK, O1, O2, True)
        apply(sol)
        M = WR.matrix_world.copy()
        tip = M @ LOC_E
        tdir = (M.to_3x3() @ tool_local).normalized()
        tilt = math.degrees(math.acos(max(-1.0, min(1.0, tdir.dot(Vector((0, 0, -1)))))))
        clear = seg_clear(J3.matrix_world.translation.copy(), tip, 40)
        rows.append({"dx": dx, "dy": dy,
                     "pick_d": round(pick_m, 3), "place_d": round(place_m, 3),
                     "pick_margin": round(L1 + L2 - pick_m, 3),
                     "place_margin": round(L1 + L2 - place_m, 3),
                     "pick_tilt": round(tilt, 1),
                     "pick_clear": round(clear, 3)})

ROOT.matrix_world = ROOT0
apply((0, 0, 0))
VL.update()

good = [r for r in rows if r["place_margin"] >= 0.12 and r["pick_margin"] >= 0.12 and r["pick_clear"] >= 0.10]
good.sort(key=lambda r: r["pick_tilt"])
print(json.dumps({"reach": round(L1 + L2, 3), "pick": [round(v, 3) for v in PICK],
                  "place": [round(v, 3) for v in PLACE],
                  "n_good": len(good), "best": good[:10], "all": rows},
                 ensure_ascii=False, indent=1))
