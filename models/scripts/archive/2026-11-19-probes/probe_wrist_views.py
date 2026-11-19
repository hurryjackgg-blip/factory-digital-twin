# -*- coding: utf-8 -*-
"""只读探测 7：手腕/夹爪近景（判断腕部实际可动轴）。
渲染 4 张，不写场景、不改关节。
"""
import bpy
import os
import json
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview\robot_pickplace\wrist_probe"
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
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

T = (-10.42, -0.95, 1.91)   # 夹爪中心
views = [
    ("w1_side", (-10.42, -2.20, 1.91), T, 60),
    ("w2_top", (-10.42, -0.95, 3.05), T, 60),
    ("w3_oblique", (-9.35, -1.90, 2.60), T, 55),
    ("w4_along", (-11.70, -2.30, 1.95), T, 60),
]
for name, loc, look, lens in views:
    cam = add_cam(loc, look, lens)
    scene.camera = cam
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)

scene.camera = old_cam
scene.render.engine = old_engine
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
scene.render.filepath = old_fp
for o in temps:
    d = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.cameras.remove(d)
print(json.dumps({"ok": True}))
