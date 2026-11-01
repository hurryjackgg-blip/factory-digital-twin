# -*- coding: utf-8 -*-
"""CHECKWEIGH_001 精细化预览渲染（临时相机，不保存 .blend）。

输出：models/preview/checkweigh_station_<view>.png
"""
import bpy
import os
from mathutils import Vector

OUT = os.environ.get(
    "CHECKWEIGH_PREVIEW_OUT",
    r"C:\dev\chizhouxueyuan25jike2ban2\models\preview",
)
os.makedirs(OUT, exist_ok=True)

TARGET = Vector((3.23, -0.29, 0.65))
VIEWS = {
    "3q": Vector((1.30, 1.60, 0.70)),
    "front": Vector((0.15, 2.00, 0.45)),
    "right": Vector((0.85, 1.50, 0.45)),
    "left": Vector((-1.55, 1.00, 0.45)),
    "back": Vector((-0.80, -1.90, 0.70)),
    "top": Vector((0.70, 0.90, 1.60)),
}

scene = bpy.context.scene
old_cam = scene.camera
old_res = (scene.render.resolution_x, scene.render.resolution_y,
           scene.render.resolution_percentage)
old_path = scene.render.filepath

cam_data = bpy.data.cameras.new("TMP_checkweigh_cam")
cam_data.lens = 45.0
cam = bpy.data.objects.new("TMP_checkweigh_cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

scene.render.resolution_x = 900
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

for name, offset in VIEWS.items():
    cam.location = TARGET + offset
    direction = TARGET - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, f"checkweigh_station_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("WROTE", scene.render.filepath)

bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_data)
scene.camera = old_cam
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
scene.render.filepath = old_path
print("DONE")
