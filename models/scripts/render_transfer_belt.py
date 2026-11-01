# -*- coding: utf-8 -*-
"""CHECKWEIGH→PACKER 补带验证渲染（活场景，不保存 .blend）。"""
import bpy
import os
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene

old = {
    "engine": sc.render.engine,
    "res": (sc.render.resolution_x, sc.render.resolution_y,
            sc.render.resolution_percentage),
    "fmt": sc.render.image_settings.file_format,
    "cam": sc.camera,
    "samples": getattr(sc.eevee, "taa_render_samples", None),
    "frame": sc.frame_current,
    "exposure": sc.view_settings.exposure,
}

cam_d = bpy.data.cameras.new("_tb_cam")
cam_d.lens = 40
cam = bpy.data.objects.new("_tb_cam", cam_d)
sc.collection.objects.link(cam)
cam.location = Vector((4.35, -1.05, 1.18))
cam.rotation_mode = "QUATERNION"
cam.rotation_quaternion = (
    Vector((3.68, -0.20, 0.79)) - cam.location
).to_track_quat("-Z", "Y")
sc.camera = cam

hidden = []
for o in bpy.data.objects:
    if (o.name.startswith("CHECKWEIGH_001__glass_")
            or o.name.startswith("PACKER_001__glass_")):
        hidden.append((o, o.hide_render))
        o.hide_render = True

sc.render.engine = "BLENDER_EEVEE"
if old["samples"] is not None:
    sc.eevee.taa_render_samples = 32
sc.render.resolution_x = 960
sc.render.resolution_y = 540
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"

for f in (77, 169):
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT, f"transfer_belt_{f:03d}.png")
    print("render", f, "->", sc.render.filepath)
    bpy.ops.render.render(write_still=True)

sc.render.engine = old["engine"]
(sc.render.resolution_x, sc.render.resolution_y,
 sc.render.resolution_percentage) = old["res"]
sc.render.image_settings.file_format = old["fmt"]
sc.camera = old["cam"]
if old["samples"] is not None:
    sc.eevee.taa_render_samples = old["samples"]
sc.frame_set(old["frame"])
sc.view_settings.exposure = old["exposure"]
for o, hr in hidden:
    o.hide_render = hr
cam_d2 = cam.data
bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_d2)
print("done (未保存 .blend)")
