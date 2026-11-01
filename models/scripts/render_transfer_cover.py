# -*- coding: utf-8 -*-
"""滑板覆盖带面的预览渲染（临时相机、EEVEE，不保存 .blend）。

输出：models/preview/transfer_cover_<view>.png
渲染完恢复引擎、采样、相机、分辨率、帧号、输出路径。
"""
import bpy
import os
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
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

cam_data = bpy.data.cameras.new("TMP_cover_cam")
cam = bpy.data.objects.new("TMP_cover_cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.resolution_x = 1000
scene.render.resolution_y = 630
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

TARGET = Vector((3.67, -0.19, 0.765))
# 用户视口实测位姿（probe_view_cam.py）
VIEW_LOC = Vector((3.4731, 0.664, 1.3756))
VIEW_ROT = Vector((0.2605, -0.8765, -0.4049)).to_track_quat("-Z", "Y").to_euler()
SHOTS = [
    # 复刻用户视口相机
    ("user", "view", 50.0),
    # 俯视近景
    ("top", (0.02, -0.55, 0.85), 60.0),
    # 从 +y 侧近看滑道段
    ("close", (0.05, 0.55, 0.22), 70.0),
]

for view, off, lens in SHOTS:
    cam.data.lens = lens
    if off == "view":
        cam.location = VIEW_LOC
        cam.rotation_euler = VIEW_ROT
    else:
        cam.location = Vector(TARGET) + Vector(off)
        cam.rotation_euler = (TARGET - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.frame_set(orig_frame)
    scene.render.filepath = os.path.join(OUT, "transfer_cover_%s.png" % view)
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
