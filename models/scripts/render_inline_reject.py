# -*- coding: utf-8 -*-
"""剔除过程关键帧预览（临时相机、EEVEE，不保存 .blend）。

输出：models/preview/reject_inline_f{027,033,040,055,066,090}.png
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

cam_data = bpy.data.cameras.new("TMP_rej_cam")
cam = bpy.data.objects.new("TMP_rej_cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.resolution_x = 860
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

cam.data.lens = 50.0
cam.location = Vector((3.4731, 0.664, 1.3756))
cam.rotation_euler = Vector((0.2605, -0.8765, -0.4049)).to_track_quat(
    "-Z", "Y").to_euler()
scene.render.resolution_x = 1000
scene.render.resolution_y = 630

for f in (27, 33, 40, 55, 66, 90):
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT, "reject_user_f%03d.png" % f)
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
