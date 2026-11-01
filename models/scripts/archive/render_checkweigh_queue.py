# -*- coding: utf-8 -*-
"""CHECKWEIGH 段直队验证渲染（活场景，不保存 .blend）。

输出：models/preview/checkweigh_queue_120/150/180.png
"""
import bpy
import os
from mathutils import Vector

OUT_DIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT_DIR, exist_ok=True)
FRAMES = (120, 150, 180)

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

cam_d = bpy.data.cameras.new("_cw_cam")
cam_d.lens = 32
cam_obj = bpy.data.objects.new("_cw_cam", cam_d)
sc.collection.objects.link(cam_obj)
cam_obj.location = Vector((3.10, -2.25, 1.95))
cam_obj.rotation_mode = "QUATERNION"
cam_obj.rotation_quaternion = (
    Vector((3.10, -0.20, 0.74)) - cam_obj.location
).to_track_quat("-Z", "Y")
sc.camera = cam_obj

lights = []
for nm, pos, en, sz in [("_cw_key", (3.0, -1.5, 2.6), 250.0, 4.0),
                        ("_cw_fill", (1.5, 0.8, 2.0), 120.0, 4.0)]:
    d = bpy.data.lights.new(nm, type="AREA")
    d.energy = en
    d.size = sz
    o = bpy.data.objects.new(nm, d)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector((3.10, -0.2, 0.74)) - o.location).to_track_quat("-Z", "Y").to_euler()
    lights.append((o, d))

sc.view_settings.exposure = -1.2
sc.render.engine = "BLENDER_EEVEE"
if old["samples"] is not None:
    sc.eevee.taa_render_samples = 24
sc.render.resolution_x = 960
sc.render.resolution_y = 540
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"

for f in FRAMES:
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT_DIR, f"checkweigh_queue_{f:03d}.png")
    print("### render", f, "->", sc.render.filepath)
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
for o, d in lights:
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.lights.remove(d)
bpy.data.objects.remove(cam_obj, do_unlink=True)
bpy.data.cameras.remove(cam_d)
print("### CHECKWEIGH 队列渲染完成（未保存 .blend）")
