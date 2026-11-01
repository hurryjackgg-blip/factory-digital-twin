# -*- coding: utf-8 -*-
"""DEMO_bag 精细化预览（临时相机、EEVEE，不保存 .blend）。

输出：models/preview/bag_refine_<view>.png
渲染完恢复引擎、采样、相机、分辨率、帧号、输出路径。
"""
import os

import bpy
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

cam_data = bpy.data.cameras.new("TMP_bag_cam")
cam = bpy.data.objects.new("TMP_bag_cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.resolution_x = 1000
scene.render.resolution_y = 700
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

BAG0 = Vector((5.3154, -0.20, 0.840))
BAG1 = Vector((4.5500, -0.20, 1.100))
USER_LOC = Vector((5.1204, 2.1977, 1.574))
USER_ROT = Vector((5.0351, 1.2324, 1.3272))

# (name, frame, target, offset-or-"user", lens)
SHOTS = [
    ("close", 159, BAG0, (0.02, 0.42, 0.06), 70.0),
    ("three_quarter", 159, BAG0, (-0.26, 0.36, 0.10), 70.0),
    ("top", 159, BAG0, (0.01, -0.01, 0.34), 65.0),
    ("bag1_grown", 214, BAG1, (0.02, 0.42, 0.06), 70.0),
    # f214 bag_1 已落至 z=1.0（关键帧 212/222 均为 1.0），顶封已展开
    ("sealed_top", 214, Vector((4.55, -0.20, 1.00)), (0.01, -0.01, 0.30), 65.0),
    ("context", 159, None, "user", 50.0),
]

for view, frame, target, off, lens in SHOTS:
    cam.data.lens = lens
    if off == "user":
        cam.location = USER_LOC
        cam.rotation_euler = (USER_ROT - USER_LOC).to_track_quat("-Z", "Y").to_euler()
    else:
        cam.location = Vector(target) + Vector(off)
        cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.frame_set(frame)
    scene.render.filepath = os.path.join(OUT, "bag_refine_%s.png" % view)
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
