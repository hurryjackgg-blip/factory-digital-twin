# -*- coding: utf-8 -*-
"""FEEDER 吸头"缸体固定、杆伸缩"预览渲染（临时相机，不保存 .blend）。

输出：models/preview/feeder_upper_static_<view>_f<frame>.png
临时切 EEVEE 出图，渲染完恢复原引擎、采样、相机、分辨率、帧号、输出路径。
"""
import bpy
import os
from mathutils import Vector

OUT = os.environ.get(
    "FEEDER_PREVIEW_OUT",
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

cam_data = bpy.data.cameras.new("TMP_feeder_cam")
cam_data.lens = 50.0
cam = bpy.data.objects.new("TMP_feeder_cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

scene.render.resolution_x = 760
scene.render.resolution_y = 760
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

TARGET = Vector((-0.716, 0.0, 0.885))
SHOTS = [
    ("front", (0.0, -0.62, 0.10)),
    ("3q", (0.42, -0.52, 0.30)),
]
FRAMES = [1, 40, 96, 181]

for view, off in SHOTS:
    cam.location = TARGET + Vector(off)
    cam.rotation_euler = (TARGET - cam.location).to_track_quat("-Z", "Y").to_euler()
    for f in FRAMES:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(
            OUT, "feeder_upper_static_%s_f%03d.png" % (view, f))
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
