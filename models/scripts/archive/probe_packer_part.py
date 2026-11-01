# -*- coding: utf-8 -*-
"""临时诊断：从截图视角渲染 PACKER 锥肩，逐个隐藏候选对象定位红箭头部件。

输出：models/preview/probe_packer_*.png（诊断用，可删）
"""
import bpy
import os
from mathutils import Vector

OUT = r"C:\dev\chizhouxueyuan25jike2ban2\models\preview"
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene

cam_d = bpy.data.cameras.new("_probe_cam")
cam_d.lens = 50
cam = bpy.data.objects.new("_probe_cam", cam_d)
sc.collection.objects.link(cam)
cam.location = Vector((4.75, -1.75, 1.62))
cam.rotation_mode = "QUATERNION"
cam.rotation_quaternion = (
    Vector((4.55, -0.20, 1.55)) - cam.location
).to_track_quat("-Z", "Y")
old_cam = sc.camera
sc.camera = cam

glass_hidden = []
for o in bpy.data.objects:
    if o.name.startswith("PACKER_001__glass_"):
        glass_hidden.append((o, o.hide_render))
        o.hide_render = True

sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = 960
sc.render.resolution_y = 540
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.view_settings.exposure = -0.6

lights = []
for nm, pos, en in [("_pk", (5.2, -1.8, 2.6), 500.0),
                    ("_pf", (3.8, 0.8, 2.2), 250.0)]:
    d = bpy.data.lights.new(nm, type="AREA")
    d.energy = en
    d.size = 3.0
    o = bpy.data.objects.new(nm, d)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector((4.55, -0.2, 1.5)) - o.location).to_track_quat("-Z", "Y").to_euler()
    lights.append((o, d))

CANDIDATES = [
    None,
    "PACKER_001__metal_b5c2c6",
    "PACKER_001__metal_c9ced2",
    "PACKER_001__dark_16191c",
    "PACKER_001__sight_d6e6ee",
    "PACKER_001__detail_former_flange",
]

for i, name in enumerate(CANDIDATES):
    hidden = []
    if name:
        o = bpy.data.objects.get(name)
        if o:
            hidden.append((o, o.hide_render))
            o.hide_render = True
    sc.frame_set(1)
    tag = name.replace("PACKER_001__", "") if name else "all"
    sc.render.filepath = os.path.join(OUT, f"probe_packer_{i}_{tag}.png")
    print("render", sc.render.filepath)
    bpy.ops.render.render(write_still=True)
    for o, hr in hidden:
        o.hide_render = hr

for o, hr in glass_hidden:
    o.hide_render = hr
for o, d in lights:
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.lights.remove(d)
sc.camera = old_cam
bpy.data.objects.remove(cam, do_unlink=True)
bpy.data.cameras.remove(cam_d)
print("done")
