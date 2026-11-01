# -*- coding: utf-8 -*-
"""包装装箱演示关键帧渲染（活场景，不保存 .blend）。

输出：models/preview/carton_pack_<frame>.png
"""
import bpy
import os
from mathutils import Vector

OUT_DIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT_DIR, exist_ok=True)
FRAMES = (220, 230, 245, 258, 290, 310, 325, 345)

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

cam_d = bpy.data.cameras.new("_carton_cam")
cam_d.lens = 40
cam_obj = bpy.data.objects.new("_carton_cam", cam_d)
sc.collection.objects.link(cam_obj)
cam_obj.location = Vector((6.85, -0.30, 0.98))
cam_obj.rotation_mode = "QUATERNION"
cam_obj.rotation_quaternion = (
    Vector((8.35, -0.20, 0.86)) - cam_obj.location
).to_track_quat("-Z", "Y")
sc.camera = cam_obj

lights = []
for nm, pos, en, sz in [("_carton_key", (7.6, -1.6, 2.8), 300.0, 3.0),
                        ("_carton_fill", (8.9, 0.6, 2.2), 140.0, 3.0)]:
    d = bpy.data.lights.new(nm, type="AREA")
    d.energy = en
    d.size = sz
    o = bpy.data.objects.new(nm, d)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector((8.05, -0.2, 0.83)) - o.location).to_track_quat("-Z", "Y").to_euler()
    lights.append((o, d))

sc.view_settings.exposure = -0.8
sc.render.engine = "BLENDER_EEVEE"
if old["samples"] is not None:
    sc.eevee.taa_render_samples = 32
sc.render.resolution_x = 960
sc.render.resolution_y = 540
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"

for f in FRAMES:
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT_DIR, f"carton_pack_{f:03d}.png")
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
print("### 装箱关键帧渲染完成（未保存 .blend）")
