# -*- coding: utf-8 -*-
"""临时诊断：渲染 CHECKWEIGH 剔除区（诊断用，可删）。"""
import bpy
import os
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene

cam_d = bpy.data.cameras.new("_cw_probe")
cam_d.lens = 40
cam = bpy.data.objects.new("_cw_probe", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = 960
sc.render.resolution_y = 540
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.view_settings.exposure = -0.5

hidden = []
for o in bpy.data.objects:
    if o.name.startswith("CHECKWEIGH_001__glass_"):
        hidden.append((o, o.hide_render))
        o.hide_render = True

lights = []
for nm, pos, en in [("_cwk", (4.2, -1.2, 2.4), 400.0),
                    ("_cwf", (2.5, 0.6, 2.0), 200.0)]:
    d = bpy.data.lights.new(nm, type="AREA")
    d.energy = en
    d.size = 3.0
    o = bpy.data.objects.new(nm, d)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector((3.5, -0.3, 0.8)) - o.location).to_track_quat("-Z", "Y").to_euler()
    lights.append((o, d))

VIEWS = [
    ("front", (3.55, -1.55, 1.15), (3.50, -0.30, 0.80)),
    ("right", (4.35, -0.35, 1.10), (3.40, -0.30, 0.80)),
    ("left", (2.60, -1.05, 1.05), (3.50, -0.32, 0.80)),
    ("top", (3.55, -0.75, 2.00), (3.50, -0.30, 0.78)),
]
for tag, pos, tgt in VIEWS:
    cam.location = Vector(pos)
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y")
    sc.frame_set(1)
    sc.render.filepath = os.path.join(OUT, f"probe_cw_{tag}.png")
    print("render", sc.render.filepath)
    bpy.ops.render.render(write_still=True)

for o, hr in hidden:
    o.hide_render = hr
for o, d in lights:
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.lights.remove(d)
cam_d2 = cam.data
bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_d2)
sc.camera = bpy.data.objects.get("DEMO_CAMERA")
print("done")
