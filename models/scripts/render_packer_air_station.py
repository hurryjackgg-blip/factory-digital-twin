# -*- coding: utf-8 -*-
"""PACKER 气动站精细建模预览渲染（临时相机，不保存 .blend）。

输出：models/preview/packer_air_station_<view>.png
"""
import bpy
import os
from mathutils import Vector

OUT = os.environ.get(
    "PACKER_PREVIEW_OUT",
    r"C:\dev\chizhouxueyuan25jike2ban2\models\preview",
)
os.makedirs(OUT, exist_ok=True)

TARGET = Vector((3.72, 0.55, 0.33))
VIEWS = {
    "3q": Vector((1.15, 1.05, 0.55)),
    "front": Vector((0.05, 1.35, 0.32)),
    "right": Vector((1.35, 0.25, 0.32)),
    "left": Vector((-1.15, 0.85, 0.50)),
    "back": Vector((-0.55, -1.25, 0.55)),
    "top": Vector((0.55, 0.75, 1.05)),
}

scene = bpy.context.scene
old_cam = scene.camera
old_res = (scene.render.resolution_x, scene.render.resolution_y,
           scene.render.resolution_percentage)
old_path = scene.render.filepath

cam_data = bpy.data.cameras.new("TMP_pneu_cam")
cam_data.lens = 60.0
cam = bpy.data.objects.new("TMP_pneu_cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

scene.render.resolution_x = 800
scene.render.resolution_y = 800
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

for name, offset in VIEWS.items():
    cam.location = TARGET + offset
    direction = TARGET - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, f"packer_air_station_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("WROTE", scene.render.filepath)

bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_data)
scene.camera = old_cam
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
scene.render.filepath = old_path
print("DONE")
