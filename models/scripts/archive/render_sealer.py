# -*- coding: utf-8 -*-
"""SEALER 袋口封口验证渲染（活场景，不保存 .blend）。

输出：models/preview/sealer_bag_150/160/170/180/190/200.png
"""
import bpy
import os
from mathutils import Vector

OUT_DIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT_DIR, exist_ok=True)
FRAMES = (150, 160, 170, 174, 180, 182, 190, 200)

sc = bpy.context.scene
old = {
    "engine": sc.render.engine,
    "res": (sc.render.resolution_x, sc.render.resolution_y,
            sc.render.resolution_percentage),
    "fmt": sc.render.image_settings.file_format,
    "cam": sc.camera,
    "samples": getattr(sc.eevee, "taa_render_samples", None),
    "frame": sc.frame_current,
    "fstart": sc.frame_start,
    "fend": sc.frame_end,
    "fps": sc.render.fps,
}

cam_d = bpy.data.cameras.new("_sealer_cam")
cam_d.lens = 58
cam = bpy.data.objects.new("_sealer_cam", cam_d)
sc.collection.objects.link(cam)
cam.rotation_mode = "QUATERNION"
cam.location = Vector((5.80, -1.80, 1.55))
cam.rotation_quaternion = (
    Vector((6.18, -0.20, 0.92)) - cam.location
).to_track_quat("-Z", "Y")
sc.camera = cam

lights = []
for nm, pos, en, sz in [("_sl_key", (7.0, -3.5, 4.5), 1200.0, 5.0),
                        ("_sl_fill", (4.5, -2.0, 3.0), 500.0, 4.0),
                        ("_sl_rim", (7.5, 2.0, 3.8), 700.0, 4.0)]:
    d = bpy.data.lights.new(nm, type="AREA")
    d.energy = en
    d.size = sz
    o = bpy.data.objects.new(nm, d)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (
        Vector((6.15, -0.2, 0.9)) - o.location
    ).to_track_quat("-Z", "Y").to_euler()
    lights.append((o, d))

sc.render.engine = "BLENDER_EEVEE"
if old["samples"] is not None:
    sc.eevee.taa_render_samples = 20
sc.render.resolution_x = 960
sc.render.resolution_y = 540
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"

for f in FRAMES:
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT_DIR, f"sealer_bag_{f:03d}.png")
    print(f"### render {f} -> {sc.render.filepath}")
    bpy.ops.render.render(write_still=True)

# 恢复
sc.render.engine = old["engine"]
(sc.render.resolution_x, sc.render.resolution_y,
 sc.render.resolution_percentage) = old["res"]
sc.render.image_settings.file_format = old["fmt"]
sc.camera = old["cam"]
if old["samples"] is not None:
    sc.eevee.taa_render_samples = old["samples"]
sc.frame_start, sc.frame_end = old["fstart"], old["fend"]
sc.render.fps = old["fps"]
sc.frame_set(old["frame"])
for o, d in lights:
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.lights.remove(d)
cam_d2 = cam.data
bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_d2)
print("### SEALER 渲染完成，设置已恢复（未保存 .blend）")
