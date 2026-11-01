# -*- coding: utf-8 -*-
"""VISION_001 分拣台两处部件精细化后的预览渲染（临时相机，不保存 .blend）。

输出：models/preview/vision_box_<view>.png / vision_bench_<view>.png
临时切 EEVEE 出图，渲染完恢复原引擎、采样、相机、分辨率、输出路径。
"""
import bpy
import os
from mathutils import Vector

OUT = os.environ.get(
    "VISION_PREVIEW_OUT",
    r"C:\dev\chizhouxueyuan25jike2ban2\models\preview",
)
os.makedirs(OUT, exist_ok=True)

scene = bpy.context.scene
old_cam = scene.camera
old_res = (scene.render.resolution_x, scene.render.resolution_y,
           scene.render.resolution_percentage)
old_path = scene.render.filepath
old_engine = scene.render.engine
old_samples = scene.cycles.samples if hasattr(scene, "cycles") else None
old_eevee = None
try:
    old_eevee = scene.eevee.taa_render_samples
except Exception:
    pass

try:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
except TypeError:
    scene.render.engine = "BLENDER_EEVEE"
try:
    scene.eevee.taa_render_samples = 64
except Exception:
    pass

cam_data = bpy.data.cameras.new("TMP_vision_cam")
cam_data.lens = 32.0
cam = bpy.data.objects.new("TMP_vision_cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

scene.render.resolution_x = 900
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

SHOTS = [
    ("vision_box_3q",     (0.75, -1.03, 0.95), (-1.55, -2.10, 0.85)),
    ("vision_box_front",  (0.75, -1.03, 0.95), (0.00, -2.75, 0.55)),
    ("vision_box_left",   (0.75, -1.03, 0.95), (-2.45, -1.10, 0.55)),
    ("vision_bench_3q",   (1.97, -1.03, 0.80), (-1.35, -1.95, 0.80)),
    ("vision_bench_front", (1.97, -1.03, 0.80), (0.00, -2.55, 0.50)),
    ("vision_bench_right", (1.97, -1.03, 0.80), (2.05, -1.15, 0.55)),
]

for name, tgt, off in SHOTS:
    target = Vector(tgt)
    cam.location = target + Vector(off)
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("WROTE", scene.render.filepath)

bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_data)
scene.camera = old_cam
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
scene.render.filepath = old_path
scene.render.engine = old_engine
if old_samples is not None:
    scene.cycles.samples = old_samples
if old_eevee is not None:
    try:
        scene.eevee.taa_render_samples = old_eevee
    except Exception:
        pass
print("DONE")
