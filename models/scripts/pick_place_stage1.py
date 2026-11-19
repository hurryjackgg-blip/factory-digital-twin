# -*- coding: utf-8 -*-
"""CHX-3 六轴机械手：从上料机（料仓 15 号工位）取工件 -> 放入加工段进料滚道。
阶段 1：只摆姿态 + 渲染关键帧静帧，用于确认路径与外观（不写 .blend、不导出 GLB）。

脚本特性：
- 幂等：基座平移量记在 root["pp_arm_offset"]，重复运行不会叠加
- 可回滚：ARM_SHIFT = (0,0,0) 再跑一次即可把基座挪回原位
- 不调用 sys.exit

参数：
  ARM_SHIFT   基座平移（米，世界 xyz）。原位置够不到加工段进料滚道，需向加工段挪 0.2 m。
  RENDER      是否渲染关键帧静帧
"""
import bpy
import os
import json
import math
from mathutils import Vector, Quaternion, Matrix

ARM_SHIFT = (0.0, 0.20, 0.0)
RENDER = True
OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\robot_pickplace\pp_stage1"
os.makedirs(OUT, exist_ok=True)

VL = bpy.context.view_layer
scene = bpy.context.scene
report = {}

ROOT = bpy.data.objects.get("六轴机械手装配体")
J1 = bpy.data.objects.get("CHX3_J1_AZIMUTH")
J2 = bpy.data.objects.get("CHX3_J2_BOOM")
J3 = bpy.data.objects.get("CHX3_J3_FOREARM")
WR = bpy.data.objects.get("CHX3_J6_WRIST")

# ---------- 1 基座平移（幂等） ----------
cur = tuple(round(v, 4) for v in ROOT.get("pp_arm_offset", [0.0, 0.0, 0.0]))
if cur != tuple(round(v, 4) for v in ARM_SHIFT):
    ROOT.location = ROOT.location + (Vector(ARM_SHIFT) - Vector(cur))
    ROOT["pp_arm_offset"] = list(ARM_SHIFT)
    VL.update()
report["root_world"] = [round(v, 3) for v in ROOT.matrix_world.translation]
report["arm_shift"] = list(ARM_SHIFT)

# ---------- 2 几何 ----------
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
E0 = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))
L1 = (O3 - O2).length
L2 = (E0 - O3).length
u0 = Vector((A2.y, -A2.x, 0.0)).normalized()
w0 = Vector((0, 0, 1))
base_az = math.atan2(u0.y, u0.x)
th1_0 = math.atan2((O3 - O2).dot(w0), (O3 - O2).dot(u0))
th2_0 = math.atan2((E0 - O3).dot(w0), (E0 - O3).dot(u0))
LOC_E = WR.matrix_world.inverted() @ E0
tool_local = LOC_E.normalized()
report["geom"] = {"O2": [round(v, 3) for v in O2], "reach": round(L1 + L2, 3),
                  "L1": round(L1, 3), "L2": round(L2, 3)}


def ik(P, elbow_up=True):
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
        Dd = (L1 + L2) - 1e-4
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


def tip_and_axis():
    M = WR.matrix_world.copy()
    tip = M @ LOC_E
    axis = (M.to_3x3() @ tool_local).normalized()
    return tip, axis, M


# ---------- 3 起放点 ----------
PICK = Vector((-9.196, -2.174, 1.02))     # 料仓 15 号工位，工件中心高度
PLACE = Vector((-9.88, 1.67, 1.06))       # 加工段进料滚道顶面 +0.01

apply((0, 0, 0))
TIP0, AX0, WR0 = tip_and_axis()

WAYPOINTS = [
    ("home", TIP0.copy()),
    ("pick_up", PICK + Vector((0, 0, 0.55))),
    ("pick", PICK.copy()),
    ("pick_lift", PICK + Vector((0, 0, 0.55))),
    ("mid", Vector((-9.70, 0.15, 1.90))),
    ("place_up", PLACE + Vector((0, 0, 0.45))),
    ("place", PLACE.copy()),
]

checks = []
for name, P in WAYPOINTS:
    sol, over = ik(P)
    apply(sol)
    tip, axis, M = tip_and_axis()
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, axis.dot(Vector((0, 0, -1)))))))
    checks.append({"wp": name, "target": [round(v, 3) for v in P],
                   "err_m": round((tip - P).length, 3),
                   "over_m": round(over, 3), "tilt_deg": round(tilt, 1),
                   "j_deg": [round(math.degrees(a), 1) for a in sol]})
report["waypoints"] = checks
apply((0, 0, 0))

# ---------- 4 渲染关键帧 ----------
if RENDER:
    temps = []

    def add_cam(loc, look, lens):
        cd = bpy.data.cameras.new("PP_CAM")
        cam = bpy.data.objects.new("PP_CAM", cd)
        scene.collection.objects.link(cam)
        cd.lens = lens
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        temps.append(cam)
        return cam

    old_cam = scene.camera
    old_engine = scene.render.engine
    old_res = (scene.render.resolution_x, scene.render.resolution_y,
               scene.render.resolution_percentage)
    old_fp = scene.render.filepath
    try:
        bpy.ops.screen.animation_cancel(restore_frame=False)
    except Exception:
        pass
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True

    cam = add_cam((-6.9, -4.3, 3.6), (-9.7, -0.2, 1.2), 30)
    scene.camera = cam
    for name, P in WAYPOINTS:
        sol, over = ik(P)
        apply(sol)
        scene.frame_set(1)
        scene.render.filepath = os.path.join(OUT, "wp_" + name + ".png")
        bpy.ops.render.render(write_still=True)

    apply((0, 0, 0))
    scene.camera = old_cam
    scene.render.engine = old_engine
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
    scene.render.filepath = old_fp
    for o in temps:
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.cameras.remove(d)

print(json.dumps(report, ensure_ascii=False, indent=1))
