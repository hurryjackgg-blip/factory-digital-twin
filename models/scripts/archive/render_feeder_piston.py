# -*- coding: utf-8 -*-
"""FEEDER 吸头活塞杆验证渲染（活场景，不保存 .blend）。"""
import bpy
import os
from mathutils import Vector

OUT_DIR = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT_DIR, exist_ok=True)
FRAMES = (1, 90, 120, 260)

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

cam_d = bpy.data.cameras.new("_feeder_cam")
cam_d.lens = 50
cam = bpy.data.objects.new("_feeder_cam", cam_d)
sc.collection.objects.link(cam)
cam.rotation_mode = "QUATERNION"
cam.location = Vector((0.20, 2.00, 1.60))
cam.rotation_quaternion = (
    Vector((-0.75, 0.00, 0.95)) - cam.location
).to_track_quat("-Z", "Y")
sc.camera = cam

lights = []
for nm, pos, en, sz in [("_fd_key", (1.0, 2.0, 3.0), 1100.0, 5.0),
                        ("_fd_fill", (-1.5, 1.5, 2.5), 500.0, 4.0),
                        ("_fd_rim", (-0.5, -2.0, 3.0), 700.0, 4.0)]:
    d = bpy.data.lights.new(nm, type="AREA")
    d.energy = en
    d.size = sz
    o = bpy.data.objects.new(nm, d)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (
        Vector((-0.75, 0.0, 0.95)) - o.location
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
    sc.render.filepath = os.path.join(OUT_DIR, f"feeder_piston_{f:03d}.png")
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
print("### FEEDER 活塞杆渲染完成，设置已恢复（未保存 .blend）")
