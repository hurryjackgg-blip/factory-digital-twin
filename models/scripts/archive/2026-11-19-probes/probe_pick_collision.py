# -*- coding: utf-8 -*-
"""只读探测 10：取件姿态干涉检查（KDTree 最近距离）。

对料仓 16 个工位、两种肘部解，检查“前臂线段 O3->E”和“大臂线段 O2->O3”
到料仓/加工段几何的最小距离，同时给出工具倾角。
用途：判断这条 4 轴臂到底能不能从料仓里取件（不掉进仓壁里）。
只读，结束关节归零。
"""
import bpy
import json
import math
from mathutils import Vector, Quaternion, kdtree

J1 = bpy.data.objects.get("CHX3_J1_AZIMUTH")
J2 = bpy.data.objects.get("CHX3_J2_BOOM")
J3 = bpy.data.objects.get("CHX3_J3_FOREARM")
WR = bpy.data.objects.get("CHX3_J6_WRIST")
ROOT = bpy.data.objects.get("六轴机械手装配体")

A2 = Vector(tuple(J2["joint_axis"])).normalized()
A3 = Vector(tuple(J3["joint_axis"])).normalized()
O1 = J1.matrix_world.translation.copy()
O2 = J2.matrix_world.translation.copy()
O3 = J3.matrix_world.translation.copy()
xs = []; ys = []; zs = []
for d in WR.children_recursive:
    if d.type == "MESH" and d.data and d.name.startswith("CHK-3"):
        mw = d.matrix_world
        for v in d.data.vertices:
            p = mw @ v.co
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
E = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))
L1 = (O3 - O2).length
L2 = (E - O3).length
u0 = Vector((A2.y, -A2.x, 0.0)).normalized()
w0 = Vector((0, 0, 1))
base_az = math.atan2(u0.y, u0.x)
th1_0 = math.atan2((O3 - O2).dot(w0), (O3 - O2).dot(u0))
th2_0 = math.atan2((E - O3).dot(w0), (E - O3).dot(u0))

# ---------- 环境点云（料仓 + 加工段，排除机械臂自己） ----------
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
            if -11.2 <= p.x <= -8.2 and -3.2 <= p.y <= 2.4 and 0.0 <= p.z <= 2.6:
                pts.append((p.x, p.y, p.z))
kd = kdtree.KDTree(len(pts))
for i, p in enumerate(pts):
    kd.insert(p, i)
kd.balance()


def seg_dist(a, b, samples=60):
    """线段 a-b 到点云的最小距离。"""
    best = 1e9
    for i in range(samples + 1):
        t = i / float(samples)
        q = a + (b - a) * t
        co, idx, d = kd.find(q)
        if d < best:
            best = d
    return best


def solve(P, elbow_up=True):
    pv = Vector((P.x - O1.x, P.y - O1.y, 0.0))
    tgt_az = math.atan2(pv.y, pv.x)
    j1 = tgt_az - base_az
    o2rel = Vector((O2.x - O1.x, O2.y - O1.y, O2.z - O1.z))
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
    bpy.context.view_layer.update()


W0 = WR.matrix_world.copy()
LOC_E = W0.inverted() @ E
tool_local = LOC_E.normalized()

rows = []
for i in range(16):
    c = bpy.data.objects.get("Magazine_Carrier_%d" % i)
    if not c:
        continue
    bb = [1e9, -1e9, 1e9, -1e9]
    for d in c.children_recursive:
        if d.type != "MESH" or not d.data:
            continue
        mw = d.matrix_world
        for v in d.data.vertices:
            p = mw @ v.co
            bb[0] = min(bb[0], p.x); bb[1] = max(bb[1], p.x)
            bb[2] = min(bb[2], p.y); bb[3] = max(bb[3], p.y)
    cx, cy = (bb[0] + bb[1]) / 2, (bb[2] + bb[3]) / 2
    for z in (1.02, 1.12):
        P = Vector((cx, cy, z))
        for up in (True, False):
            sol, over = solve(P, up)
            apply(sol)
            M = WR.matrix_world.copy()
            tip = M @ LOC_E
            tdir = (M.to_3x3() @ tool_local).normalized()
            tilt = math.degrees(math.acos(max(-1.0, min(1.0, tdir.dot(Vector((0, 0, -1)))))))
            O3n = J3.matrix_world.translation.copy()
            O2n = J2.matrix_world.translation.copy()
            d_fore = seg_dist(O3n, tip, 50)
            d_boom = seg_dist(O2n, O3n, 30)
            rows.append({"carrier": i, "z": z, "branch": "up" if up else "down",
                         "tilt_deg": round(tilt, 1),
                         "err_m": round((tip - P).length, 4),
                         "over_m": round(over, 3),
                         "clear_forearm": round(d_fore, 3),
                         "clear_boom": round(d_boom, 3)})
apply((0, 0, 0))

ok = [r for r in rows if r["over_m"] <= 0 and r["clear_forearm"] > 0.08 and r["clear_boom"] > 0.08]
ok.sort(key=lambda r: r["tilt_deg"])
print(json.dumps({"n_points": len(pts), "n_cases": len(rows),
                  "clear_cases": len(ok), "best": ok[:10],
                  "all": rows}, ensure_ascii=False, indent=1))
