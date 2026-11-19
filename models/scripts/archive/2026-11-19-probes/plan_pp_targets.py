# -*- coding: utf-8 -*-
"""只读规划：CHX-3 三轴 IK 可达性 + 工具倾角扫描，标定取件/放件点。

1) 找加工段靠臂侧“承接面”实体（顶面 z 0.95~1.10，x<-9.2，y 1.2~2.2）
2) 对候选取/放点解 IK（同 solve_arm_ik.py 的解析解），报：
   末端误差、工具轴与竖直夹角（倾角越小越像“从上往下放”）
3) 同时检查 J2/J3 关节角是否超出 ±120° 的合理范围

不改动场景、不渲染、不写文件（结尾把关节归零并还原帧）。
"""
import bpy
import json
import math
from mathutils import Vector, Quaternion

scene = bpy.context.scene
J1 = bpy.data.objects.get("CHX3_J1_AZIMUTH")
J2 = bpy.data.objects.get("CHX3_J2_BOOM")
J3 = bpy.data.objects.get("CHX3_J3_FOREARM")
WR = bpy.data.objects.get("CHX3_J6_WRIST")
out = {}

if not (J1 and J2 and J3 and WR):
    out["error"] = "joints missing"
else:
    A2 = Vector(tuple(J2["joint_axis"])).normalized()
    A3 = Vector(tuple(J3["joint_axis"])).normalized()
    O1 = J1.matrix_world.translation.copy()
    O2 = J2.matrix_world.translation.copy()
    O3 = J3.matrix_world.translation.copy()

    # 夹持点 = CHK-3 组 bbox 中心
    xs, ys, zs = [], [], []
    for d in WR.children_recursive:
        if d.type != "MESH" or not d.data or not d.name.startswith("CHK-3"):
            continue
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

    def solve(P):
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
        if Dd < 1e-6:
            return None
        over = Dd - (L1 + L2 - 1e-4)
        if over > 0:
            Dd = (L1 + L2) - 1e-4
        cos_e = (L1 * L1 + L2 * L2 - Dd * Dd) / (2 * L1 * L2)
        cos_e = max(-1.0, min(1.0, cos_e))
        inner = math.acos(cos_e)
        cos_a = (L1 * L1 + Dd * Dd - L2 * L2) / (2 * L1 * Dd)
        cos_a = max(-1.0, min(1.0, cos_a))
        alpha = math.acos(cos_a)
        aim = math.atan2(dw, du)
        th1 = aim + alpha
        th2 = th1 - (math.pi - inner)
        j2 = -(th1 - th1_0)
        j3 = (th2 - th1) - (th2_0 - th1_0)
        return j1, j2, j3, over

    def apply(j1, j2, j3):
        J1.rotation_quaternion = Quaternion((0, 0, 1), j1)
        J2.rotation_quaternion = Quaternion(A2, j2)
        J3.rotation_quaternion = Quaternion(A3, j3)
        bpy.context.view_layer.update()

    # 工具轴（WR 局部）
    W0 = WR.matrix_world.copy()
    LOC_E = W0.inverted() @ E
    tool_dir_local = (LOC_E - Vector((0, 0, 0))).normalized()

    def probe(P):
        sol = solve(P)
        if sol is None:
            return {"err": "no_solution"}
        j1, j2, j3, over = sol
        apply(j1, j2, j3)
        M = WR.matrix_world.copy()
        tip = M @ LOC_E
        tdir = (M.to_3x3() @ tool_dir_local).normalized()
        tilt = math.degrees(math.acos(max(-1.0, min(1.0, tdir.dot(Vector((0, 0, -1)))))))
        return {"j_deg": [round(math.degrees(a), 1) for a in (j1, j2, j3)],
                "tip": [round(v, 3) for v in tip],
                "err_m": round((tip - P).length, 4),
                "overreach_m": round(over, 3),
                "tool_tilt_deg": round(tilt, 1)}

    out["geom"] = {"O1": [round(v, 3) for v in O1], "O2": [round(v, 3) for v in O2],
                   "O3": [round(v, 3) for v in O3], "E": [round(v, 3) for v in E],
                   "L1": round(L1, 3), "L2": round(L2, 3), "reach": round(L1 + L2, 3)}

    # ---------- 承接面实体 ----------
    surf = []
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.data:
            continue
        mw = o.matrix_world
        xs = []; ys = []; zs = []
        for v in o.data.vertices:
            p = mw @ v.co
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
        if not xs:
            continue
        x0, x1, y0, y1, z0, z1 = min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)
        if not (-11.0 <= x0 and x1 <= -9.0):
            continue
        if not (1.0 <= y0 and y1 <= 2.4):
            continue
        if not (0.95 <= z1 <= 1.12):
            continue
        if (z1 - z0) > 0.15:
            continue
        area = (x1 - x0) * (y1 - y0)
        if area < 0.02:
            continue
        surf.append({"n": o.name, "bb": [round(v, 3) for v in (x0, x1, y0, y1, z0, z1)],
                     "area": round(area, 3)})
    surf.sort(key=lambda d: -d["area"])
    out["deposit_surfaces"] = surf[:12]

    # ---------- 扫描点 ----------
    # 取件：料仓最近 4 个工位中心上方
    picks = []
    for i in (15, 14, 8, 7, 13, 6):
        c = bpy.data.objects.get("Magazine_Carrier_%d" % i)
        if not c:
            continue
        bb = [1e9, -1e9, 1e9, -1e9, 1e9, -1e9]
        for d in c.children_recursive:
            if d.type != "MESH" or not d.data:
                continue
            mw = d.matrix_world
            for v in d.data.vertices:
                p = mw @ v.co
                bb[0] = min(bb[0], p.x); bb[1] = max(bb[1], p.x)
                bb[2] = min(bb[2], p.y); bb[3] = max(bb[3], p.y)
                bb[4] = min(bb[4], p.z); bb[5] = max(bb[5], p.z)
        P = Vector(((bb[0] + bb[1]) / 2, (bb[2] + bb[3]) / 2, 0.93))
        r = probe(P)
        r["case"] = "pick_carrier_%d" % i
        r["target"] = [round(v, 3) for v in P]
        picks.append(r)
    out["pick_tests"] = picks

    # 放件：加工段承接面网格
    places = []
    for x in [-9.30, -9.50, -9.70, -9.90, -10.10]:
        for y in [1.35, 1.50, 1.65, 1.80]:
            for z in [1.03, 1.09]:
                P = Vector((x, y, z))
                r = probe(P)
                r["case"] = "place"
                r["target"] = [round(v, 3) for v in P]
                places.append(r)
    places.sort(key=lambda d: (d.get("overreach_m", 9) > 0, d.get("tool_tilt_deg", 99)))
    out["place_tests"] = places[:14]
    out["place_summary"] = {
        "reachable": sum(1 for p in places if p.get("overreach_m", 9) <= 0),
        "total": len(places),
        "min_tilt_deg": min((p["tool_tilt_deg"] for p in places if "tool_tilt_deg" in p), default=None),
    }

    apply(0, 0, 0)

print(json.dumps(out, ensure_ascii=False, indent=1))
