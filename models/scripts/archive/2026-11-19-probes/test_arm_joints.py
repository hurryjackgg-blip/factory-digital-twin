# -*- coding: utf-8 -*-
"""验证关节拆分：渲染中性姿态 + J1/J2/J3 分别转动后的姿态。
渲染完把关节旋转恢复为 identity。不保存 .blend。
"""
import bpy
import os
import math
from mathutils import Vector, Quaternion

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\robot_pickplace\joint_test"
os.makedirs(OUT, exist_ok=True)

J1 = bpy.data.objects.get("CHX3_J1_AZIMUTH")
J2 = bpy.data.objects.get("CHX3_J2_BOOM")
J3 = bpy.data.objects.get("CHX3_J3_FOREARM")
missing = [n for n, o in (("J1", J1), ("J2", J2), ("J3", J3)) if o is None]
print("missing:", missing)

AX1 = Vector((0.0, 0.0, 1.0))
AX2 = Vector(tuple(J2["joint_axis"])).normalized() if J2 else Vector((0.7306, -0.6828, 0.0))
AX3 = Vector(tuple(J3["joint_axis"])).normalized() if J3 else Vector((-0.7306, 0.6828, 0.0))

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

cam_data = bpy.data.cameras.new("PROBE_JT")
cam = bpy.data.objects.new("PROBE_JT", cam_data)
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
cam_data.lens = 34.0
cam.location = Vector((-7.6, -3.4, 3.2))
cam.rotation_euler = (Vector((-9.7, -0.5, 1.3)) - cam.location).to_track_quat('-Z', 'Y').to_euler()


def set_rot(j1=0.0, j2=0.0, j3=0.0):
    if J1:
        J1.rotation_quaternion = Quaternion(AX1, j1)
    if J2:
        J2.rotation_quaternion = Quaternion(AX2, j2)
    if J3:
        J3.rotation_quaternion = Quaternion(AX3, j3)
    bpy.context.view_layer.update()


def shoot(name):
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name)


D = math.radians
cases = [
    ("t0_neutral", 0, 0, 0),
    ("t1_J1_30", D(30), 0, 0),
    ("t2_J1_63", D(63), 0, 0),
    ("t3_J1_63_J2_20", D(63), D(20), 0),
    ("t4_J1_63_J2_40", D(63), D(40), 0),
    ("t5_J1_63_J2_40_J3_30", D(63), D(40), D(30)),
    ("t6_J2_m20", 0, D(-20), 0),
]
for name, a1, a2, a3 in cases:
    set_rot(a1, a2, a3)
    shoot(name)

# 复原
set_rot(0, 0, 0)
bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_data)
scene.camera = old_cam
scene.render.engine = old_engine
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
scene.render.filepath = old_fp
scene.frame_set(old_frame)
print("restored")
