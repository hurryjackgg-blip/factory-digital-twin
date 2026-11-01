# -*- coding: utf-8 -*-
"""FEEDER_001 底座柜体精细化预览（临时相机，渲染后删除并恢复设置）。

输出 models/preview/feeder_cabinet_<view>.png
"""
import bpy
import os
from mathutils import Vector

OUT = os.environ.get(
    "FEEDER_CABINET_PREVIEW_OUT",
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
old_samples = None
try:
    old_samples = scene.eevee.taa_render_samples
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

cam_data = bpy.data.cameras.new("TMP_feeder_cabinet_cam")
cam_data.lens = 55.0
cam = bpy.data.objects.new("TMP_feeder_cabinet_cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

scene.render.resolution_x = 900
scene.render.resolution_y = 675
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

TARGET = Vector((-0.990, 0.020, 0.330))
SHOTS = [
    ("front", (0.00, 1.55, 0.32), TARGET),
    ("3q", (-1.25, 1.55, 0.55), TARGET),
    ("side", (-1.70, 0.35, 0.40), TARGET),
    ("close", (0.55, 1.05, 0.18), Vector((-0.990, 0.120, 0.330))),
]

scene.frame_set(228)
for view, off, tgt in SHOTS:
    cam.location = tgt + Vector(off)
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, "feeder_cabinet_%s.png" % view)
    bpy.ops.render.render(write_still=True)
    print("WROTE", scene.render.filepath)

bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_data)
scene.camera = old_cam
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
scene.render.filepath = old_path
scene.render.engine = old_engine
if old_samples is not None:
    try:
        scene.eevee.taa_render_samples = old_samples
    except Exception:
        pass
scene.frame_set(orig_frame)
print("DONE frame", scene.frame_current)
