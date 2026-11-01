# -*- coding: utf-8 -*-
"""CHECKWEIGH 剔除废料盒精细化预览（临时相机，不保存 .blend）。

输出：models/preview/reject_bin_<view>.png
- 闭合状态（帧 1）：3q / front / top
- 开盖状态（帧 30）：open_3q / open_top
"""
import bpy
import os
from mathutils import Vector

OUT = os.environ.get(
    "REJECT_BIN_PREVIEW_OUT",
    r"C:\dev\chizhouxueyuan25jike2ban2\models\preview",
)
os.makedirs(OUT, exist_ok=True)

TARGET = Vector((3.58, -0.45, 0.09))
VIEWS = {
    "3q": (1, Vector((-0.43, 1.05, 0.21))),
    "front": (1, Vector((-0.18, 1.00, 0.15))),
    "back": (1, Vector((-0.20, -0.75, 0.35))),
    "open_3q": (30, Vector((-0.43, 1.05, 0.25))),
    "open_front": (30, Vector((-0.18, 1.00, 0.20))),
    "open_back": (30, Vector((-0.20, -0.75, 0.40))),
}

scene = bpy.context.scene
old_cam = scene.camera
old_res = (scene.render.resolution_x, scene.render.resolution_y,
           scene.render.resolution_percentage)
old_path = scene.render.filepath
old_frame = scene.frame_current

cam_data = bpy.data.cameras.new("TMP_reject_bin_cam")
cam_data.lens = 70.0
cam = bpy.data.objects.new("TMP_reject_bin_cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

scene.render.resolution_x = 800
scene.render.resolution_y = 800
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

for name, (frame, offset) in VIEWS.items():
    scene.frame_set(frame)
    cam.location = TARGET + offset
    direction = TARGET - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, f"reject_bin_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("WROTE", scene.render.filepath)

bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_data)
scene.camera = old_cam
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
scene.render.filepath = old_path
scene.frame_set(old_frame)
print("DONE frame", scene.frame_current)
