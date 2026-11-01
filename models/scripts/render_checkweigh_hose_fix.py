# -*- coding: utf-8 -*-
"""CHECKWEIGH 蓝管接线 + 黑斜杆修复的预览渲染（临时相机，不保存 .blend）。

输出：models/preview/checkweigh_hose_fix_<view>.png
渲染完恢复引擎、采样、相机、分辨率、帧号、输出路径。
"""
import bpy
import os
from mathutils import Vector

OUT = os.environ.get(
    "HOSE_PREVIEW_OUT",
    r"C:\dev\chizhouxueyuan25jike2ban2\models\preview",
)
os.makedirs(OUT, exist_ok=True)

scene = bpy.context.scene
orig_frame = scene.frame_current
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
    scene.eevee.taa_render_samples = 48
except Exception:
    pass

cam_data = bpy.data.cameras.new("TMP_hose_cam")
cam_data.lens = 50.0
cam = bpy.data.objects.new("TMP_hose_cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.resolution_x = 820
scene.render.resolution_y = 820
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

TARGET = Vector((3.44, -0.34, 0.86))
SHOTS = [
    ("front", (0.02, -0.85, 0.12)),
    ("3q", (0.55, -0.62, 0.30)),
    ("close", (0.30, -0.42, 0.18)),
]
FRAMES = [orig_frame]

for view, off in SHOTS:
    cam.location = TARGET + Vector(off)
    cam.rotation_euler = (TARGET - cam.location).to_track_quat("-Z", "Y").to_euler()
    if view == "close":
        cam.data.lens = 85.0
    for f in FRAMES:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(OUT, "checkweigh_hose_fix_%s.png" % view)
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
scene.frame_set(orig_frame)
print("DONE")
