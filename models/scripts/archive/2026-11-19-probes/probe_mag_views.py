# -*- coding: utf-8 -*-
"""只读探测 9：料仓开口方向 + 取件姿态干涉检查。

A) 料仓顶部/朝向臂一侧：渲染 3 张（俯视、从臂侧平视、斜俯视）
B) 用 IK 摆到取件姿态（carrier 15），渲染 2 张近景，看前臂是否穿墙
结束后关节归零。只读，不保存 .blend。
"""
import bpy
import os
import json
import math
from mathutils import Vector, Quaternion

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\robot_pickplace\mag_probe"
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene

J1 = bpy.data.objects.get("CHX3_J1_AZIMUTH")
J2 = bpy.data.objects.get("CHX3_J2_BOOM")
J3 = bpy.data.objects.get("CHX3_J3_FOREARM")
WR = bpy.data.objects.get("CHX3_J6_WRIST")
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


def solve(P):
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
    if Dd > L1 + L2 - 1e-4:
        Dd = L1 + L2 - 1e-4
    cos_e = max(-1.0, min(1.0, (L1 * L1 + L2 * L2 - Dd * Dd) / (2 * L1 * L2)))
    inner = math.acos(cos_e)
    cos_a = max(-1.0, min(1.0, (L1 * L1 + Dd * Dd - L2 * L2) / (2 * L1 * Dd)))
    alpha = math.acos(cos_a)
    aim = math.atan2(dw, du)
    th1 = aim + alpha
    th2 = th1 - (math.pi - inner)
    return (j1, -(th1 - th1_0), (th2 - th1) - (th2_0 - th1_0))


def apply(j):
    J1.rotation_quaternion = Quaternion((0, 0, 1), j[0])
    J2.rotation_quaternion = Quaternion(A2, j[1])
    J3.rotation_quaternion = Quaternion(A3, j[2])
    bpy.context.view_layer.update()


temps = []


def add_cam(loc, look, lens):
    cd = bpy.data.cameras.new("PROBE_CAM")
    cam = bpy.data.objects.new("PROBE_CAM", cd)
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
scene.render.resolution_x = 1400
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.display.shading.light = 'STUDIO'
scene.display.shading.color_type = 'MATERIAL'
scene.display.shading.show_shadows = True
scene.display.shading.show_cavity = True
scene.frame_set(1)

apply((0, 0, 0))
# A 料仓观察
for name, loc, look, lens in [
        ("m1_top", (-8.6, -2.3, 4.4), (-8.6, -2.3, 0.9), 40),
        ("m2_from_arm", (-8.9, -0.3, 1.9), (-8.9, -2.3, 1.0), 35),
        ("m3_iso", (-6.6, -3.9, 2.6), (-8.9, -2.3, 1.0), 35)]:
    cam = add_cam(loc, look, lens)
    scene.camera = cam
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)

# B 取件姿态
PICK = Vector((-9.196, -2.174, 0.92))
apply(solve(PICK))
for name, loc, look, lens in [
        ("p1_pick_side", (-7.4, -1.2, 2.4), (-9.4, -2.2, 1.0), 40),
        ("p2_pick_front", (-8.9, 0.4, 1.9), (-8.9, -2.2, 1.0), 45)]:
    cam = add_cam(loc, look, lens)
    scene.camera = cam
    scene.render.filepath = os.path.join(OUT, name + ".png")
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
print(json.dumps({"ok": True}))
