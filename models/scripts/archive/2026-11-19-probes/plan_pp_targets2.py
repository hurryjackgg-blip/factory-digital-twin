# -*- coding: utf-8 -*-
"""只读规划 2：两种肘部解 + 更宽扫描，找“工具最接近竖直”的取/放点。

对每个目标点分别求 elbow-up / elbow-down 两组解，报末端误差与工具倾角。
只读；结尾关节归零。
"""
import bpy
import json
import math
from mathutils import Vector, Quaternion

J1 = bpy.data.objects.get("CHX3_J1_AZIMUTH")
J2 = bpy.data.objects.get("CHX3_J2_BOOM")
J3 = bpy.data.objects.get("CHX3_J3_FOREARM")
WR = bpy.data.objects.get("CHX3_J6_WRIST")
out = {}

A2 = Vector(tuple(J2["joint_axis"])).normalized()
A3 = Vector(tuple(J3["joint_axis"])).normalized()
O1 = J1.matrix_world.translation.copy()
O2 = J2.matrix_world.translation.copy()
O3 = J3.matrix_world.translation.copy()

xs, ys, zs = [], [], []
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


def plane_angle(v):
    return math.atan2(v.dot(w0), v.dot(u0))


th1_0 = plane_angle(O3 - O2)
th2_0 = plane_angle(E - O3)


def solve(P, elbow_up=True):
    pv = Vector((P.x - O1.x, P.y - O1.y, 0.0))
    if pv.length < 1e-6:
        return None
    tgt_az = math.atan2(pv.y, pv.x)
    j1 = tgt_az - base_az
    o2rel = Vector((O2.x - O1.x, O2.y - O1.y, O2.z - O1.z))
    c, s = math.cos(j1), math.sin(j1)
    o2r = Vector((c * o2rel.x - s * o2rel.y, s * o2rel.x + c * o2rel.y, o2rel.z))
    O2p = O1 + o2r
    u = Vector((math.cos(tgt_az), math.sin(tgt_az), 0.0))
    d = P - O2p
    du = d.dot(u)
    dw = d.dot(w0)
    Dd = math.hypot(du, dw)
    over = Dd - (L1 + L2 - 1e-4)
    if over > 0:
        Dd = (L1 + L2) - 1e-4
    cos_e = max(-1.0, min(1.0, (L1 * L1 + L2 * L2 - Dd * Dd) / (2 * L1 * L2)))
    inner = math.acos(cos_e)
    cos_a = max(-1.0, min(1.0, (L1 * L1 + Dd * Dd - L2 * L2) / (2 * L1 * Dd)))
    alpha = math.acos(cos_a)
    aim = math.atan2(dw, du)
    th1 = aim + alpha if elbow_up else aim - alpha
    th2 = th1 - (math.pi - inner) if elbow_up else th1 + (math.pi - inner)
    j2 = -(th1 - th1_0)
    j3 = (th2 - th1) - (th2_0 - th1_0)
    return j1, j2, j3, over


def apply(j1, j2, j3):
    J1.rotation_quaternion = Quaternion((0, 0, 1), j1)
    J2.rotation_quaternion = Quaternion(A2, j2)
    J3.rotation_quaternion = Quaternion(A3, j3)
    bpy.context.view_layer.update()


W0 = WR.matrix_world.copy()
LOC_E = W0.inverted() @ E
tool_local = LOC_E.normalized()


def probe(P):
    best = None
    for up in (True, False):
        sol = solve(P, up)
        if sol is None:
            continue
        j1, j2, j3, over = sol
        apply(j1, j2, j3)
        M = WR.matrix_world.copy()
        tip = M @ LOC_E
        tdir = (M.to_3x3() @ tool_local).normalized()
        tilt = math.degrees(math.acos(max(-1.0, min(1.0, tdir.dot(Vector((0, 0, -1)))))))
        r = {"branch": "up" if up else "down",
             "j_deg": [round(math.degrees(a), 1) for a in (j1, j2, j3)],
             "tip": [round(v, 3) for v in tip],
             "err_m": round((tip - P).length, 4),
             "over_m": round(over, 3),
             "tilt_deg": round(tilt, 1)}
        if best is None or (r["over_m"] <= 0 and r["tilt_deg"] < best["tilt_deg"]):
            best = r
    return best


# 料仓：16 个载盘中心上方（料面 z≈0.90）
picks = []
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
    P = Vector(((bb[0] + bb[1]) / 2, (bb[2] + bb[3]) / 2, 0.92))
    r = probe(P)
    if r:
        r["case"] = "pick_c%d" % i
        r["target"] = [round(v, 3) for v in P]
        picks.append(r)
picks.sort(key=lambda d: (d["over_m"] > 0, d["tilt_deg"]))
out["pick_best"] = picks[:8]

# 加工段：网格
places = []
for x in [-9.0, -9.3, -9.6, -9.9, -10.2]:
    for y in [1.30, 1.45, 1.60, 1.75, 1.90]:
        for z in [0.97, 1.03, 1.09]:
            P = Vector((x, y, z))
            r = probe(P)
            if r:
                r["target"] = [round(v, 3) for v in P]
                places.append(r)
places.sort(key=lambda d: (d["over_m"] > 0, d["tilt_deg"]))
out["place_best"] = places[:12]
out["place_stats"] = {"n": len(places),
                      "min_tilt": min(p["tilt_deg"] for p in places),
                      "reachable": sum(1 for p in places if p["over_m"] <= 0)}
out["geom"] = {"L1": round(L1, 3), "L2": round(L2, 3), "reach": round(L1 + L2, 3)}
apply(0, 0, 0)
print(json.dumps(out, ensure_ascii=False, indent=1))
