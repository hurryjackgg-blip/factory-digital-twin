# -*- coding: utf-8 -*-
"""FEEDER 取放横移预览（临时相机，不保存 .blend）。

取 = 料仓柱（x≈-0.99，顶面 z0.8445），放 = 带面（x=-0.7158，z≈0.750）。
输出 models/preview/feeder_pick_place_<view>_f<frame>.png。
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
    scene.eevee.taa_render_samples = 32
except Exception:
    pass

cam_data = bpy.data.cameras.new("TMP_feeder_pick_cam")
cam_data.lens = 45.0
cam = bpy.data.objects.new("TMP_feeder_pick_cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

scene.render.resolution_x = 900
scene.render.resolution_y = 675
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

TARGET = Vector((-0.855, 0.0, 0.90))
SHOTS = [
    ("front", (0.0, -1.05, 0.20)),
    ("3q", (0.55, -0.95, 0.45)),
]
FRAMES = [17, 21, 30, 43]

for view, off in SHOTS:
    cam.location = TARGET + Vector(off)
    cam.rotation_euler = (TARGET - cam.location).to_track_quat("-Z", "Y").to_euler()
    for f in FRAMES:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(
            OUT, "feeder_pick_place_%s_f%03d.png" % (view, f))
        bpy.ops.render.render(write_still=True)
        print("WROTE", scene.render.filepath)

bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_data)
scene.camera = old_cam
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = old_res
scene.render.filepath = old_path
scene.render.engine = old_engine
if old_eevee is not None:
    try:
        scene.eevee.taa_render_samples = old_eevee
    except Exception:
        pass
scene.frame_set(orig_frame)
print("DONE")
