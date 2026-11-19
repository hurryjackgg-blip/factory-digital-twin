# -*- coding: utf-8 -*-
"""CHX-3 三轴解析 IK + 可达性验证。

链条：O1(J1 轴心,竖直) -> O2(J2) -> O3(J3) -> E(夹持点)
已知几何（世界坐标，J1=0 时）：
  O1 = 底盘推力轴承中心
  O2 = 大臂减速机法兰中点
  O3 = 小臂关节轴芯中点
  E  = 前爪夹持点（由 GRIPPER bbox 推算）

在“臂平面”内做 2 连杆解析 IK；J1 负责把平面转到目标方位。
输出各姿态末端的实际世界坐标与目标误差，并渲染验证图。
渲染结束恢复关节为 0。不保存 .blend。
"""
import bpy
import os
import json
import math
from mathutils import Vector, Quaternion

D = math.radians
OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\robot_pickplace\ik_test"
os.makedirs(OUT, exist_ok=True)

J1 = bpy.data.objects.get("CHX3_J1_AZIMUTH")
J2 = bpy.data.objects.get("CHX3_J2_BOOM")
J3 = bpy.data.objects.get("CHX3_J3_FOREARM")
WR = bpy.data.objects.get("CHX3_J6_WRIST")

rep = {}
if not (J1 and J2 and J3 and WR):
    rep["error"] = "joints missing"
    print(json.dumps(rep, ensure_ascii=False))
else:
    A2 = Vector(tuple(J2["joint_axis"])).normalized()
    A3 = Vector(tuple(J3["joint_axis"])).normalized()
    O1 = J1.matrix_world.translation.copy()
    O2 = J2.matrix_world.translation.copy()
    O3 = J3.matrix_world.translation.copy()

    # 夹持点：GRIPPER 组 bbox 中心（比固定座更贴近实际夹持位置）
    xs, ys, zs = [], [], []
    for d in WR.children_recursive:
        if d.type != "MESH" or not d.data or not d.name.startswith("CHK-3"):
            continue
        mw = d.matrix_world
        for v in d.data.vertices:
            p = mw @ v.co
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
    E = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))

    rep["geom"] = {"O1": [round(v, 4) for v in O1], "O2": [round(v, 4) for v in O2],
                   "O3": [round(v, 4) for v in O3], "E": [round(v, 4) for v in E],
                   "L1": round((O3 - O2).length, 4), "L2": round((E - O3).length, 4)}

    # ---- 初始平面内角度 ----
    # 平面基：u0 = A2 x Z（与关节轴垂直的水平方向），保证严格在臂平面内
    u0 = Vector((A2.y, -A2.x, 0.0)).normalized()
    w0 = Vector((0, 0, 1))
    base_az = math.atan2(u0.y, u0.x)

    def plane_angle(v):
        return math.atan2(v.dot(w0), v.dot(u0))

    th1_0 = plane_angle(O3 - O2)
    th2_0 = plane_angle(E - O3)
    L1 = (O3 - O2).length
    L2 = (E - O3).length
    rep["init_angles_deg"] = {"boom": round(math.degrees(th1_0), 2),
                              "forearm": round(math.degrees(th2_0), 2),
                              "base_az": round(math.degrees(base_az), 2)}

    def Rz(a):
        c, s = math.cos(a), math.sin(a)
        return Vector((c, s, 0.0)), s

    def solve(P):
        """返回 (j1, j2, j3) 弧度。P 为目标夹持点世界坐标。"""
        # 1) J1：让臂平面水平朝向指向 P
        pv = Vector((P.x - O1.x, P.y - O1.y, 0.0))
        if pv.length < 1e-6:
            return None
        tgt_az = math.atan2(pv.y, pv.x)
        j1 = tgt_az - base_az
        # 2) 旋转后的 O2（O2 相对 O1 随 J1 公转）
        o2rel = Vector((O2.x - O1.x, O2.y - O1.y, O2.z - O1.z))
        c, s = math.cos(j1), math.sin(j1)
        o2r = Vector((c * o2rel.x - s * o2rel.y, s * o2rel.x + c * o2rel.y, o2rel.z))
        O2p = O1 + o2r
        # 3) 平面内 2 连杆
        u = Vector((math.cos(tgt_az), math.sin(tgt_az), 0.0))
        d = P - O2p
        du = d.dot(u)
        dw = d.dot(w0)
        Dd = math.hypot(du, dw)
        if Dd < 1e-6:
            return None
        if Dd > (L1 + L2) - 1e-4:
            Dd = (L1 + L2) - 1e-4      # 贴极限
        cos_e = (L1 * L1 + L2 * L2 - Dd * Dd) / (2 * L1 * L2)
        cos_e = max(-1.0, min(1.0, cos_e))
        inner = math.acos(cos_e)                 # 内角
        cos_a = (L1 * L1 + Dd * Dd - L2 * L2) / (2 * L1 * Dd)
        cos_a = max(-1.0, min(1.0, cos_a))
        alpha = math.acos(cos_a)
        aim = math.atan2(dw, du)
        th1 = aim + alpha                        # 肘上
        th2 = th1 - (math.pi - inner)
        # 4) 关节增量
        # J2 绕 A2 正向使平面角减小：abs_boom = -j2
        # J3 与 A2 平行反向，小臂绝对角 = -j2 + j3
        # 因此 j3 必须按“相对肘角变化”给，不能按绝对角
        j2 = -(th1 - th1_0)
        j3 = (th2 - th1) - (th2_0 - th1_0)
        return j1, j2, j3

    def apply(j1, j2, j3):
        # J1 绕世界 Z；J2/J3 的固有轴在 J1 局部系里保持不变
        # （J1 的旋转已经作用在 J2 上，故局部轴仍是 A2 / A3）
        J1.rotation_quaternion = Quaternion((0, 0, 1), j1)
        J2.rotation_quaternion = Quaternion(A2, j2)
        J3.rotation_quaternion = Quaternion(A3, j3)
        bpy.context.view_layer.update()

    WR0 = WR.matrix_world.copy()
    LOCAL_E = WR0.inverted() @ E

    def tip():
        return WR.matrix_world @ LOCAL_E

    # ---- 目标点 ----
    PICK = Vector((-9.196, -2.174, 0.95))     # 料仓最近工位料面
    PLACE = Vector((-9.30, 0.90, 1.05))       # 七工位靠机器人一侧接料面
    HOME = E.copy()

    cases = [("ik0_home", HOME), ("ik1_pick_hover", PICK + Vector((0, 0, 0.25))),
             ("ik2_pick", PICK), ("ik3_place", PLACE),
             ("ik4_place_hover", PLACE + Vector((0, 0, 0.25)))]

    scene = bpy.context.scene
    old_cam = scene.camera
    old_engine = scene.render.engine
    old_res = (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage)
    old_fp = scene.render.filepath
    old_frame = scene.frame_current
    try:
        bpy.ops.screen.animation_cancel(restore_frame=False)
    except Exception:
        pass
    cam_data = bpy.data.cameras.new("PROBE_IK")
    cam = bpy.data.objects.new("PROBE_IK", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    try:
        scene.display.shading.light = 'STUDIO'
        scene.display.shading.color_type = 'MATERIAL'
        scene.display.shading.show_shadows = False
        scene.display.shading.show_cavity = True
    except Exception as e:
        print("shading:", e)
    scene.frame_set(1)
    cam_data.type = 'PERSP'
    cam_data.lens = 30.0
    cam.location = Vector((-6.2, -4.6, 4.2))
    cam.rotation_euler = (Vector((-9.6, -0.8, 1.1)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

    res = []
    for name, P in cases:
        sol = solve(P)
        if sol is None:
            res.append({"case": name, "error": "no solution"})
            continue
        j1, j2, j3 = sol
        apply(j1, j2, j3)
        T = tip()
        res.append({"case": name,
                    "target": [round(v, 3) for v in P],
                    "tip": [round(v, 3) for v in T],
                    "err_m": round((T - P).length, 4),
                    "joints_deg": [round(math.degrees(a), 1) for a in (j1, j2, j3)]})
        scene.render.filepath = os.path.join(OUT, name + ".png")
        bpy.ops.render.render(write_still=True)

    rep["cases"] = res

    apply(0, 0, 0)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data)
    scene.camera = old_cam
    scene.render.engine = old_engine
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
    scene.render.filepath = old_fp
    scene.frame_set(old_frame)

print(json.dumps(rep, ensure_ascii=False, indent=1))
